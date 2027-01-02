package tokenizer

import "testing"

// TestEveryModelHasTheOneTable holds that each model and each table the
// gateway names gives the o200k_base codec, which counts as the package it
// stands in for does.
func TestEveryModelHasTheOneTable(t *testing.T) {
	for _, model := range []Model{GPT5, GPT41, GPT4o, O1, O3, O4Mini, GPT4, GPT35Turbo, ""} {
		codec, err := ForModel(model)
		if err != nil || codec.GetName() != string(O200kBase) {
			t.Fatalf("%q: %v, %v", model, codec, err)
		}
	}
	for _, encoding := range []Encoding{O200kBase, Cl100kBase} {
		codec, err := Get(encoding)
		if err != nil || codec.GetName() != string(O200kBase) {
			t.Fatalf("%q: %v, %v", encoding, codec, err)
		}
	}
	codec, err := Get(O200kBase)
	if err != nil {
		t.Fatal(err)
	}
	count, err := codec.Count("hello world, 你好世界")
	if err != nil || count != 6 {
		t.Errorf("counted %d tokens, %v", count, err)
	}
}
