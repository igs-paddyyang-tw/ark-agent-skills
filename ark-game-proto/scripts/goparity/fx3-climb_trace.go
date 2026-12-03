// slotproto-trace（fx3-climb／福星高照3）— 逐局輸出 Go 快測引擎（C++ 福星高照3A 移植，SFMT）結果，給 tests/go_parity.js 對照（不改引擎任何檔案）。
// 本款引擎是 package main（portkit 單檔），不能被 import → 這支改呼叫引擎自己的逐局追蹤：
//   go run . -config <cfg> -n <n> -seed <seed> -workers 1 -trace <tmp> -report <tmp>
// portkit -trace 每行「局號(1 起) 總贏分 主遊戲贏分 SFMT累計耗用 rand累計」→ 轉成 go_parity.js 的格式：
//   i set mg fgw total grp sp calls（set 恆 -1、fgw = 總 − 主＝步步高升＋JP、grp 有特色 0／無 -1、sp 0、calls = SFMT 累計耗用）
// 標頭帶 rng=sfmt → go_parity.js 改用 src/sfmt-rand.js；calls 欄逐手比對 RNG 耗用（比贏分更嚴：抽值順序差一步就不同）。
package main

import (
	"bufio"
	"flag"
	"fmt"
	"os"
	"os/exec"
	"path/filepath"
	"strconv"
	"strings"
)

func main() {
	cfg := flag.String("config", "", "快測設定檔（quicktest/config/live.json）")
	seed := flag.Int64("seed", 42, "亂數種子（SFMT init_gen_rand）")
	n := flag.Int("n", 10000, "手數")
	fgOnly := flag.Bool("fg-only", false, "只輸出有特色的局")
	flag.Parse()
	if *cfg == "" {
		fmt.Fprintln(os.Stderr, "需要 --config")
		os.Exit(2)
	}
	tmp, err := os.MkdirTemp("", "fx3trace")
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(2)
	}
	defer os.RemoveAll(tmp)
	tr, rp := filepath.Join(tmp, "trace.txt"), filepath.Join(tmp, "report.txt")
	cmd := exec.Command("go", "run", ".", "-config", *cfg, "-n", strconv.Itoa(*n), "-seed", strconv.FormatInt(*seed, 10), "-workers", "1", "-trace", tr, "-report", rp)
	cmd.Stdout, cmd.Stderr = os.Stderr, os.Stderr
	if err := cmd.Run(); err != nil {
		fmt.Fprintln(os.Stderr, "引擎 -trace 失敗：", err)
		os.Exit(2)
	}
	f, err := os.Open(tr)
	if err != nil {
		fmt.Fprintln(os.Stderr, err)
		os.Exit(2)
	}
	defer f.Close()
	out := bufio.NewWriter(os.Stdout)
	defer out.Flush()
	fmt.Fprintf(out, "# seed=%d n=%d line_bet=1 max_win=0 fg_only=%t rng=sfmt\n", *seed, *n, *fgOnly)
	sc := bufio.NewScanner(f)
	sc.Buffer(make([]byte, 1<<20), 1<<20)
	for sc.Scan() {
		p := strings.Fields(sc.Text())
		if len(p) < 4 {
			continue
		}
		i, _ := strconv.ParseInt(p[0], 10, 64)
		win, _ := strconv.ParseInt(p[1], 10, 64)
		mg, _ := strconv.ParseInt(p[2], 10, 64)
		calls := p[3]
		fg := win - mg
		grp := -1
		if fg > 0 {
			grp = 0
		}
		if *fgOnly && grp < 0 {
			continue
		}
		fmt.Fprintf(out, "%d -1 %d %d %d %d 0 %s\n", i-1, mg, fg, win, grp, calls)
	}
}
