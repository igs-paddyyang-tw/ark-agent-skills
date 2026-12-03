// slotproto-trace（fu-collect／福星高照4）— 逐局輸出 Go 快測引擎（福星指路，全域 math/rand）結果，給 tests/go_parity.js 對照（不改引擎任何檔案）。
// 用法：放到 <engine>/cmd/slotproto-trace/main.go，於 engine 目錄執行：
//   go run ./cmd/slotproto-trace --config ../config/live.json --seed 42 --n 100000 > trace.txt
// --config：引擎自己的 odds.LoadProbSetting 讀（json 覆蓋 NewProbSetting 原值）；空白 = 引擎原表。
// rand.Seed 自檢同 frame-chest（Go 1.24+ 模組需 GODEBUG=randseednop=0；引擎 main.go 已有 //go:debug，本檔也加）。
// FG 組別：引擎沒有逐局記組別 → 比對 recorder.InitialSymbolEnterTimes[顆數][組] 前後差。
// FG 贏分 = 封頂後盤面總分（不含 JP；JP 只進 recorder，同引擎預設 QT_TRACE_JP_IN_WIN 關閉）。
// 輸出每行：i setIndex mgWin fgWin total group(-1=無FG) scCount
//go:debug randseednop=0
package main

import (
	game_process "FastTest/game"
	"FastTest/jackpot"
	"FastTest/odds"
	"FastTest/play_data"
	"FastTest/recorder"
	"bufio"
	"flag"
	"fmt"
	"math/rand"
	"os"
)

func main() {
	cfg := flag.String("config", "", "ProbSetting JSON（空白 = odds.NewProbSetting()）")
	seed := flag.Int64("seed", 42, "亂數種子")
	n := flag.Int("n", 10000, "手數")
	fgOnly := flag.Bool("fg-only", false, "只輸出進 FG 的局")
	flag.Parse()
	ps := odds.NewProbSetting()
	if *cfg != "" {
		var err error
		if ps, err = odds.LoadProbSetting(*cfg); err != nil {
			fmt.Fprintln(os.Stderr, err)
			os.Exit(2)
		}
	}
	rand.Seed(*seed)
	a := rand.Int63()
	if b := rand.New(rand.NewSource(*seed)).Int63(); a != b {
		fmt.Fprintln(os.Stderr, "rand.Seed 無效（Go 1.24+ 模組）：請設 GODEBUG=randseednop=0")
		os.Exit(2)
	}
	rand.Seed(*seed)

	pi := play_data.NewPlayInfo(ps.Line_bet, ps.Bet_Line, ps.Bet_Cost, ps.Extra_Cost, ps.ExtraSetting)
	rec := recorder.NewDataRecorder(pi, 1<<30, "slotproto-trace")
	jm := jackpot.NewJackpotManager(ps.Line_bet, ps.JackpotAccRate, ps.JackpotMultiple)
	game_process.InitGameProcess(ps, rec, jm)

	out := bufio.NewWriter(os.Stdout)
	defer out.Flush()
	if devnull, err := os.OpenFile(os.DevNull, os.O_WRONLY, 0); err == nil {
		os.Stdout = devnull
	}
	fmt.Fprintf(out, "# seed=%d n=%d line_bet=%d bet_cost=%d max_win=%d fg_only=%t\n", *seed, *n, ps.Line_bet, ps.Bet_Cost, ps.MaxWin, *fgOnly)
	mr := play_data.NewMainResult()
	guarantee := 0
	for i := 0; i < *n; i++ {
		rs := rec.ReelSetBetTimes
		enter := rec.InitialSymbolEnterTimes
		if ps.GuarenteeSpinEnable {
			guarantee++
		}
		var total int64
		guarantee, total = game_process.GameProcess(mr, pi, guarantee)
		mg := mr.TotalWin
		sc := mr.ScatterCount
		mr.Clear()
		set := -1
		for k := range rs {
			if rec.ReelSetBetTimes[k] != rs[k] {
				set = k
			}
		}
		grp := -1
		for c := range enter {
			for t := range enter[c] {
				if rec.InitialSymbolEnterTimes[c][t] != enter[c][t] {
					grp = t
				}
			}
		}
		if *fgOnly && grp < 0 {
			continue
		}
		fmt.Fprintf(out, "%d %d %d %d %d %d %d\n", i, set, mg, total-mg, total, grp, sc)
	}
}
