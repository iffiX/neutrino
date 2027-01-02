package tokenizer

import "github.com/tiktoken-go/tokenizer.upstream/codec"

// Codec splits a text into tokens and puts it together again.
type Codec interface {
	GetName() string
	Count(string) (int, error)
	Encode(string) ([]uint, []string, error)
	Decode([]uint) (string, error)
}

// Model is an OpenAI model's name.
type Model string

// Encoding is a token table's name.
type Encoding string

// Models the gateway asks a codec for.
const (
	O1         Model = "o1"
	O3         Model = "o3"
	O4Mini     Model = "o4-mini"
	GPT5       Model = "gpt-5"
	GPT41      Model = "gpt-4.1"
	GPT4o      Model = "gpt-4o"
	GPT4       Model = "gpt-4"
	GPT35Turbo Model = "gpt-3.5-turbo"
)

// Tables the gateway asks a codec for.
const (
	Cl100kBase Encoding = "cl100k_base"
	O200kBase  Encoding = "o200k_base"
)

// Get returns the o200k_base codec for every table. Its error is always nil.
func Get(Encoding) (Codec, error) {
	return codec.NewO200kBase(), nil
}

// ForModel returns the o200k_base codec for every model. Its error is always
// nil.
func ForModel(Model) (Codec, error) {
	return codec.NewO200kBase(), nil
}
