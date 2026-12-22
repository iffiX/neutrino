package main

import (
	"slices"
	"strings"
)

// parseList reads one of the lists NetBird's core hands out as text, such as
// `100.64.0.0/10;192.168.10.0/24`: each item once, sorted, blanks dropped.
func parseList(text string) []string {
	var items []string
	for _, item := range strings.FieldsFunc(text, func(r rune) bool { return r == ';' || r == ',' }) {
		item = strings.TrimSpace(item)
		if item != "" && !slices.Contains(items, item) {
			items = append(items, item)
		}
	}
	slices.Sort(items)
	return items
}
