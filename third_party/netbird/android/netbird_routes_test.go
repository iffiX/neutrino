package main

import (
	"slices"
	"testing"
)

func TestParseListSortsAndDropsBlanksAndRepeats(t *testing.T) {
	got := parseList("192.168.10.0/24; 100.64.0.0/10;;100.64.0.0/10,10.0.0.0/8")
	want := []string{"10.0.0.0/8", "100.64.0.0/10", "192.168.10.0/24"}
	if !slices.Equal(got, want) {
		t.Fatalf("got %v", got)
	}
	if parseList("") != nil {
		t.Fatal("an empty text gave items")
	}
}
