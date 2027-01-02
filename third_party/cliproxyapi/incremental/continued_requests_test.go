package incremental

import (
	"slices"
	"testing"
)

func TestContinuedRequestsDropTheOldest(t *testing.T) {
	list := NewContinuedRequests(2)
	if got := list.List(); got == nil || len(got) != 0 {
		t.Fatalf("a new list is %v", got)
	}
	for _, id := range []string{"a", "", "b", "c"} {
		list.Add(id)
	}
	if got := list.List(); !slices.Equal(got, []string{"b", "c"}) {
		t.Fatal(got)
	}
	list.Drop("b")
	if got := list.List(); !slices.Equal(got, []string{"c"}) {
		t.Fatal(got)
	}
}
