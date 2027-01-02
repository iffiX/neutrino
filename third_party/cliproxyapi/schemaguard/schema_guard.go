package schemaguard

import (
	"encoding/json"
	"errors"
	"fmt"
	"net/http"
	"slices"
	"strings"

	"github.com/iffiX/neutrino/third_party/cliproxyapi/jsonscan"
)

// Rule limits the regular expressions in the JSON schemas of a request. A
// limit of 0 checks nothing.
type Rule struct {
	// Models lists served names. A name that ends in * matches every name
	// that starts with the rest.
	Models []string `yaml:"models"`
	// PatternDepthMax is the deepest nesting of groups in one pattern.
	PatternDepthMax int `yaml:"pattern_depth_max"`
	// PatternLengthMax is the longest pattern in bytes.
	PatternLengthMax int `yaml:"pattern_length_max"`
}

// Refusal is the reason a request is refused.
type Refusal struct {
	Reason string
}

// schemaWalk checks the schemas of one request against one rule.
type schemaWalk struct {
	jsonscan.Scanner
	rule  Rule
	depth int
}

// Top-level fields that hold the conversation. A schema in them is only the
// one of a tool added in the middle.
var conversationFields = []string{"contents", "input", "instructions", "messages", "prompt", "system"}

// Schema members whose own members are named by the schema's author.
var nameMaps = []string{"$defs", "definitions", "dependentSchemas", "patternProperties", "properties"}

// Schema members that hold data.
var dataMembers = []string{"const", "default", "enum", "example", "examples"}

// Check returns an error for a rule that names no model or limits nothing.
func (r Rule) Check() error {
	if len(r.Models) == 0 || slices.Contains(r.Models, "") {
		return ErrRuleNoModel
	}
	if r.PatternDepthMax < 0 || r.PatternLengthMax < 0 || r.PatternDepthMax+r.PatternLengthMax == 0 {
		return ErrRuleNoLimit
	}
	return nil
}

// Inspect returns the first refusal among the rules that name the model, or
// nil. A body that cannot be read is refused too, because no limit was
// checked in it.
func Inspect(rules []Rule, model string, body []byte) *Refusal {
	for _, rule := range rules {
		if !rule.matches(model) {
			continue
		}
		walk := schemaWalk{Scanner: jsonscan.Scanner{Text: body}, rule: rule}
		err := walk.request()
		var refused *refusedError
		if errors.As(err, &refused) {
			return &Refusal{Reason: refused.reason}
		}
		if err != nil {
			return &Refusal{Reason: "The request body is not valid JSON, or it nests too deep."}
		}
	}
	return nil
}

// Status returns the HTTP status of a refusal.
func (r *Refusal) Status() int { return http.StatusBadRequest }

// Body returns the refusal in the error shape of the request's format.
func (r *Refusal) Body(format string) []byte {
	detail := map[string]any{"type": "invalid_request_error", "message": r.Reason}
	answer := map[string]any{"error": detail}
	if format == "claude" {
		answer["type"] = "error"
	} else {
		detail["code"] = "schema_refused"
		detail["param"] = nil
	}
	body, err := json.Marshal(answer)
	if err != nil {
		return nil
	}
	return body
}

// matches reports whether the rule names the model. The gateway reads a part
// in parentheses at a name's end as a setting, and it is left out here.
func (r Rule) matches(model string) bool {
	model = strings.ToLower(strings.TrimSpace(model))
	if open := strings.LastIndexByte(model, '('); open > 0 && strings.HasSuffix(model, ")") {
		model = model[:open]
	}
	return slices.ContainsFunc(r.Models, func(name string) bool {
		name = strings.ToLower(name)
		if prefix, isPrefix := strings.CutSuffix(name, "*"); isPrefix {
			return strings.HasPrefix(model, prefix)
		}
		return model == name
	})
}

func (w *schemaWalk) request() error {
	err := w.Members(func(name jsonscan.Span, isEscaped bool) error {
		field, err := w.name(name, isEscaped)
		if err != nil {
			return err
		}
		if slices.Contains(conversationFields, field) {
			return w.conversation()
		}
		return w.schema(false, false)
	})
	if err == nil && w.SkipSpace() != 0 {
		err = jsonscan.ErrInvalid
	}
	return err
}

// conversation looks for tools inside the conversation.
func (w *schemaWalk) conversation() error {
	return w.nested(func() error {
		switch w.SkipSpace() {
		case '[':
			return w.Elements(w.conversation)
		case '{':
			return w.Members(func(name jsonscan.Span, isEscaped bool) error {
				member, err := w.name(name, isEscaped)
				if err != nil {
					return err
				}
				switch member {
				case "tool", "tools":
					return w.schema(false, false)
				case "input":
					_, err = w.Skip()
					return err
				}
				return w.conversation()
			})
		}
		_, err := w.Skip()
		return err
	})
}

// schema checks one value. isNameMap says that the value's members are named
// by the schema's author, and isPatternMap that the names are patterns.
func (w *schemaWalk) schema(isNameMap, isPatternMap bool) error {
	return w.nested(func() error {
		switch w.SkipSpace() {
		case '[':
			return w.Elements(func() error { return w.schema(false, false) })
		case '{':
			return w.Members(func(name jsonscan.Span, isEscaped bool) error {
				member, err := w.name(name, isEscaped)
				if err != nil {
					return err
				}
				switch {
				case isPatternMap:
					if err = w.pattern(member); err != nil {
						return err
					}
				case isNameMap:
				case member == "pattern" && w.SkipSpace() == '"':
					text, isTextEscaped, errText := w.String()
					if errText != nil {
						return errText
					}
					if member, err = w.name(text, isTextEscaped); err != nil {
						return err
					}
					return w.pattern(member)
				case slices.Contains(dataMembers, member):
					_, err = w.Skip()
					return err
				case slices.Contains(nameMaps, member):
					return w.schema(true, member == "patternProperties")
				}
				return w.schema(false, false)
			})
		}
		_, err := w.Skip()
		return err
	})
}

func (w *schemaWalk) nested(visit func() error) error {
	if w.depth == jsonscan.DepthMax {
		return jsonscan.ErrInvalid
	}
	w.depth++
	defer func() { w.depth-- }()
	return visit()
}

// name returns a string's text.
func (w *schemaWalk) name(span jsonscan.Span, isEscaped bool) (string, error) {
	if !isEscaped {
		return string(span.Of(w.Text)), nil
	}
	var text string
	if json.Unmarshal(w.Text[span.Start-1:span.End+1], &text) != nil {
		return "", jsonscan.ErrInvalid
	}
	return text, nil
}

func (w *schemaWalk) pattern(text string) error {
	if limit := w.rule.PatternLengthMax; limit > 0 && len(text) > limit {
		return &refusedError{fmt.Sprintf("A pattern in the request's JSON schema is %d bytes long. The limit for this model is %d.", len(text), limit)}
	}
	if limit := w.rule.PatternDepthMax; limit > 0 {
		// Engines differ on a ] that comes first in a character class.
		if depth := max(groupDepth(text, false), groupDepth(text, true)); depth > limit {
			return &refusedError{fmt.Sprintf("A pattern in the request's JSON schema nests its groups %d deep. The limit for this model is %d.", depth, limit)}
		}
	}
	return nil
}

// groupDepth returns the deepest nesting of groups in a regular expression.
// isFirstLiteral says that a ] right after the [ of a class belongs to it.
func groupDepth(pattern string, isFirstLiteral bool) int {
	depth, deepest := 0, 0
	isClass := false
	for i := 0; i < len(pattern); i++ {
		switch c := pattern[i]; {
		case c == '\\':
			i++
		case isClass:
			isClass = c != ']'
		case c == '[':
			isClass = true
			if i+1 < len(pattern) && pattern[i+1] == '^' {
				i++
			}
			if isFirstLiteral && i+1 < len(pattern) && pattern[i+1] == ']' {
				i++
			}
		case c == '(':
			depth++
			deepest = max(deepest, depth)
		case c == ')' && depth > 0:
			depth--
		}
	}
	return deepest
}
