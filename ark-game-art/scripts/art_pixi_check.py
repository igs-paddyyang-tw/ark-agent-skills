#!/usr/bin/env python3
"""art_pixi_check.py — （選用）用真的 PixiJS v8 解析圖集：確認 Spritesheet、AnimatedSprite、trim 還原、anchor 都對

Usage:
    python art_pixi_check.py <atlas_dir> --pixi <node_modules/pixi.js/dist/pixi.min.js> [--shot check.png]

需要：playwright（python）＋ Chromium、本機 pixi.min.js（npm i pixi.js）。沒有就跳過本步——art_qa.py 才是必過的守門。
檢查：每個 animations.<state> 的格數與 manifest 相同；每格 texture.orig 等於格子尺寸（trim 有還原）；
      defaultAnchor 等於 manifest.anchor；AnimatedSprite 可建立並加入舞台。
exit：0 通過；1 不符；2 環境缺件
"""
import sys

if __name__ == "__main__" and ({"-h", "--help"} & set(sys.argv[1:]) or len(sys.argv) < 2):
    print(__doc__ or "")
    raise SystemExit(0)

import base64
import json
from pathlib import Path

PAGE = """<!DOCTYPE html><html><body><script>__PIXI__</script><script>
(async()=>{try{
 const J=__JSON__, M=__MAN__;
 const app=new PIXI.Application(); await app.init({width:M.cell[0]*Object.keys(M.states).length,height:M.cell[1],backgroundAlpha:0});
 document.body.appendChild(app.canvas);
 const tex=await PIXI.Assets.load({src:"__DATA__",loadParser:"loadTextures"});
 const sheet=new PIXI.Spritesheet(tex,J); await sheet.parse();
 const out={states:{},errors:[]}; let x=0;
 for(const [st,info] of Object.entries(M.states)){
   const frames=sheet.animations[st]||[]; out.states[st]=frames.length;
   if(frames.length!==info.frames) out.errors.push(st+' 格數 '+frames.length+'≠'+info.frames);
   for(const t of frames){ if(t.orig.width!==M.cell[0]||t.orig.height!==M.cell[1]) {out.errors.push(st+' orig '+t.orig.width+'x'+t.orig.height); break;}
     if(Math.abs(t.defaultAnchor.x-M.anchor.x)>1e-3||Math.abs(t.defaultAnchor.y-M.anchor.y)>1e-3){out.errors.push(st+' anchor');break;} }
   const a=new PIXI.AnimatedSprite(frames); a.animationSpeed=info.fps/60; a.x=x+M.cell[0]*M.anchor.x; a.y=M.cell[1]*M.anchor.y; a.gotoAndStop(Math.floor(frames.length/2)); app.stage.addChild(a); x+=M.cell[0];
 }
 app.render(); window.__result=out;
}catch(e){window.__result={errors:[String(e)],states:{}}}})();
</script></body></html>"""


def main() -> int:
    a = sys.argv[1:]
    opt = lambda n, d=None: a[a.index(n) + 1] if n in a else d
    d = Path(a[0]).resolve()      # 1.0.1：相對路徑轉絕對（page_file.as_uri() 只吃絕對路徑）
    pixi = Path(opt("--pixi", "")).resolve()
    try:
        from playwright.sync_api import sync_playwright
    except ImportError:
        print("⏭  沒有 playwright，略過（pip install playwright && playwright install chromium）")
        return 2
    if not pixi.is_file():
        print("⏭  找不到 --pixi 指定的 pixi.min.js，略過（npm i pixi.js）")
        return 2
    man = json.loads((d / "manifest.json").read_text(encoding="utf-8"))
    sheet = (d / man["atlas"]["data"]).read_text(encoding="utf-8")
    data = "data:image/png;base64," + base64.b64encode((d / man["atlas"]["image"]).read_bytes()).decode()
    html = (PAGE.replace("__PIXI__", pixi.read_text(encoding="utf-8").replace("</script>", "<\\/script>")).replace("__JSON__", sheet)
            .replace("__MAN__", json.dumps(man, ensure_ascii=False)).replace("__DATA__", data))
    page_file = d / "qa" / "_pixi_check.html"
    page_file.parent.mkdir(parents=True, exist_ok=True)
    page_file.write_text(html, encoding="utf-8")
    with sync_playwright() as p:
        b = p.chromium.launch(args=["--use-gl=swiftshader", "--enable-unsafe-swiftshader"])
        pg = b.new_page()
        pg.goto(page_file.as_uri())
        pg.wait_for_function("window.__result !== undefined", timeout=20000)
        res = pg.evaluate("window.__result")
        if "--shot" in a:
            pg.locator("canvas").screenshot(path=opt("--shot"), omit_background=True)
        b.close()
    page_file.unlink()
    if res["errors"]:
        print("❌ PixiJS 解析不符：" + "；".join(res["errors"]))
        return 1
    print("✅ PixiJS v8 解析通過：" + "、".join(f"{k}×{v}" for k, v in res["states"].items()) + "（trim 還原、anchor 正確）")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
