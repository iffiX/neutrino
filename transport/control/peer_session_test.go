package control

import "testing"

func TestPathRankPutsCloudflareBetweenFrpAndTheRelay(t *testing.T) {
	order := []string{PathLan, PathDirect, PathNetbird, PathSakuraFrp, PathCloudflare, PathSshRelay, "other"}
	for index := 1; index < len(order); index++ {
		if pathRank(order[index-1]) >= pathRank(order[index]) {
			t.Fatalf("%s ranks no better than %s", order[index-1], order[index])
		}
	}
}
