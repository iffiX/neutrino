package thread

import (
	"testing"
	"time"
)

func TestAnswerStore(t *testing.T) {
	now := time.Unix(1000, 0)
	store := NewAnswerStore(time.Minute, 2)
	store.now = func() time.Time { return now }
	a, b, c := NameDigest("a"), NameDigest("b"), NameDigest("c")
	store.Keep(a, KeptAnswer{MessageID: "1"})
	store.Keep(a, KeptAnswer{MessageID: "2"})
	if answer, isKept := store.Take(a); !isKept || answer.MessageID != "2" {
		t.Fatalf("got %+v %t", answer, isKept)
	}
	if _, isKept := store.Take(a); isKept {
		t.Fatal("one answer is taken twice")
	}
	store.Keep(a, KeptAnswer{})
	store.Keep(b, KeptAnswer{})
	store.Keep(c, KeptAnswer{})
	if _, isKept := store.Take(a); isKept || store.Len() != 2 {
		t.Fatal("the oldest answer stays over the limit")
	}
	now = now.Add(time.Minute)
	if _, isKept := store.Take(b); isKept {
		t.Fatal("an answer outlives its age")
	}
	store.Keep(a, KeptAnswer{})
	if store.Len() != 1 {
		t.Fatal("old answers stay in the store")
	}
}

func TestPauseStore(t *testing.T) {
	now := time.Unix(1000, 0)
	store := NewPauseStore(2)
	store.now = func() time.Time { return now }
	a, b, c := NameDigest("a"), NameDigest("b"), NameDigest("c")
	store.Pause(a, time.Hour)
	store.Pause(a, time.Minute)
	now = now.Add(2 * time.Minute)
	if !store.IsPaused(a) || store.IsPaused(b) {
		t.Fatal("a shorter pause ends a longer one")
	}
	store.Pause(b, time.Minute)
	store.Pause(c, time.Minute)
	if len(store.until) != 2 || !store.IsPaused(c) {
		t.Fatalf("%d pauses", len(store.until))
	}
	now = now.Add(2 * time.Hour)
	if store.IsPaused(a) || store.IsPaused(c) {
		t.Fatal("a pause outlives its age")
	}
}
