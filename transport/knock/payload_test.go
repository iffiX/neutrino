package knock

import "testing"

// FuzzParsePayload reads any bytes as message 1's payload and checks that a
// payload read names one of the two roles and marshals back the same.
func FuzzParsePayload(f *testing.F) {
	f.Add([]byte(`{"protocol":5,"role":"agent","is_join":false,"time":1761600000000000000}`))
	f.Add([]byte(`{"protocol":5,"role":"client","is_join":true,"time":-1}}}}`))
	f.Fuzz(func(t *testing.T, data []byte) {
		payload, err := ParsePayload(data)
		if err != nil {
			return
		}
		if payload.Role != KnockRoleAgent && payload.Role != KnockRoleClient {
			t.Fatalf("role %q read", payload.Role)
		}
		encoded, err := payload.Marshal()
		if err != nil {
			t.Fatal(err)
		}
		if again, err := ParsePayload(encoded); err != nil || again != payload {
			t.Fatalf("%+v read back as %+v, %v", payload, again, err)
		}
	})
}
