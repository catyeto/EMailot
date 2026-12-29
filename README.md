# EMailot / 閭偣澶?
[涓枃](#涓枃) 路 [English](#english)

> 闈㈠悜閭欢鍟嗗彂銆佷紒涓氳皟鐮斿拰鍟嗕笟浼欎即鑱旂郴鐨勬闈㈠伐浣滃彴銆? 
> 涓€涓鍦ㄥ叕寮€娴嬭瘯鐨勫熀纭€璁捐鐗堟湰锛屾杩庣ぞ鍖哄弬涓庤皟璇曘€佷紭鍖栧拰鍏卞悓寮€鍙戙€?
<div align="center">
  <img src="docs/assets/mail-workspace.png" alt="EMailot mail workspace" width="900">
</div>

## 涓枃

### 椤圭洰绠€浠?
**EMailot锛堥偖鐐瑰锛?* 鏄竴涓笓娉ㄤ簬閭欢 LLM 缇ゅ彂涓庡晢涓氫紮浼寸鐞嗙殑杞欢椤圭洰銆傚綋鍓嶇増鏈浜庡熀纭€璁捐鍜屽叕寮€娴嬭瘯闃舵锛屼富瑕佹彁渚涳細

- 浼佷笟鍚嶅崟绠＄悊銆佸鍏ャ€佸幓閲嶄笌鍦ㄧ嚎缂栬緫
- AI 浼佷笟璋冪爺 Agent 涓庡杞?Function Calling
- 瀹樼綉銆丅ing 鍜屾祻瑙堝櫒鐖櫕淇℃伅閲囬泦
- 閭欢 HTML 鍐欎綔銆佹帓鐗堛€佹牸寮忔鏌ヤ笌鎵归噺鍙戦€?- 鏀朵欢绠便€佽崏绋跨銆佸凡鍙戦€佷笌鏀朵欢绠辩鐞?- Windows 缁胯壊鍏嶅畨瑁呫€佷竴閿墦鍖呬笌绂荤嚎娴忚鍣ㄦ彃浠舵敮鎸?
> 鍚庣画璁″垝缁х画寮€鍙戣嚜鍔ㄥ寲鐗堟湰銆佽嚜鍔ㄨ皟鐮斻€佽嚜鍔ㄨ窡杩涚瓑鑳藉姏銆?
### 蹇€熷紑濮?
#### Windows锛氱豢鑹插厤瀹夎鐗?
1. 瑙ｅ帇椤圭洰闄勫甫鎴栧彂甯冮〉闈㈡彁渚涚殑缁胯壊鍏嶅畨瑁?ZIP銆?2. 鍙屽嚮 `鍙屽嚮鍚姩_閭偣澶?bat`銆?3. 娴忚鍣ㄨ嚜鍔ㄦ墦寮€ `http://127.0.0.1:3789`銆?4. 鍦ㄥ啓淇″伐浣滃彴鎴?AI 璋冪爺椤甸潰寮€濮嬩娇鐢ㄣ€?
涓嶆兂鐪嬪埌榛戞锛屽彲鍙屽嚮 `鏃犻粦妗嗗惎鍔╛閭偣澶?vbs`銆?
#### 浠庢簮鐮佽繍琛?
```bat
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
python bridge_server.py
```

鎵撳紑娴忚鍣ㄨ闂細`http://127.0.0.1:3789`

濡傞渶娴忚鍣ㄨ嚜鍔ㄥ寲锛屽畨瑁?Playwright锛?
```bat
python -m pip install playwright
python -m playwright install chromium
```

Linux / macOS锛?
```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python bridge_server.py
```

> 棣栨杩愯搴斾娇鐢ㄦ湰鍦版垨绉佹湁鐜涓殑娴嬭瘯璐﹀彿锛岄伩鍏嶈鍙戠湡瀹為偖浠躲€傛壒閲忓彂閫佸墠璇锋牳瀵规敹浠朵汉銆侀€€璁㈡祦绋嬨€佸彂閫侀鐜囧拰鏁版嵁鏉ユ簮銆?
### 涓昏妯″潡

| 妯″潡 | 鍔熻兘 |
|---|---|
| 鍐欎俊宸ヤ綔鍙?| 鍙鍖栫紪杈戙€丠TML 婧愮爜銆丄I 鎺掔増銆佹牸寮忔鏌ャ€侀檮浠跺紡涓婚瀹氬埗 |
| 浼佷笟璋冪爺 Agent | 鑷姩鎼滅储銆佺埇鍙栥€佹牳鏌ャ€佸幓閲嶃€佽ˉ鍏ㄥ拰鎵归噺缁撴灉瀵煎嚭 |
| 浼犵粺鐖櫕 | 瀹樼綉銆丅ing銆佷紒鏌ユ煡銆佺埍浼佹煡銆佸ぉ鐪兼煡绛夌珯鐐归噰闆?|
| 閭欢鏀跺彂 | SMTP 鍙戜欢銆両MAP 鏀朵欢銆佽崏绋裤€佸凡鍙戦€併€佹敹浠剁 |
| 鎵撳寘鍙戝竷 | Windows 缁胯壊鐗堛€佺绾跨増鍜屽崟鏂囦欢 EXE |

### 鐩綍缁撴瀯

```text
bridge_server.py       Flask 鍚庣涓庨偖浠躲€佺埇铏€丩LM API
static/
  index.html           涓荤晫闈?  app.js               鍓嶇浜や簰涓?Agent 宸ヤ綔娴?  styles.css           鐣岄潰鏍峰紡
  icons/               鍥炬爣涓庣晫闈㈣祫婧?build_all_in_one.bat   Windows 涓€閿墦鍖呰剼鏈?build_all_in_one.sh    Linux/macOS 涓€閿墦鍖呰剼鏈?requirements.txt       Python 渚濊禆
```

### 寮€婧愪笌鍟嗕笟浣跨敤

鏈」鐩簮鐮侀噰鐢?**Apache License 2.0** 寮€婧愩€傚厑璁镐粬浜哄湪閬靛畧璁稿彲璇併€佷繚鐣欑増鏉冧笌璁稿彲澹版槑鐨勫墠鎻愪笅浣跨敤銆佷慨鏀广€佸垎鍙戯紝鍖呮嫭鍟嗕笟鐢ㄩ€斻€?
- 娆㈣繋鎻愪氦 Issue銆佸缓璁€佽ˉ涓併€佹祴璇曟姤鍛婂拰鏂囨。鏀硅繘銆?- 娆㈣繋涓汉銆佸洟闃熷拰浼佷笟鍏卞悓浼樺寲椤圭洰銆?- 鍚庣画鍟嗕笟鐗堟湰鍜岃嚜鍔ㄥ寲 SaaS 涓嶅奖鍝嶆湰鐗堟簮鐮佺殑 Apache-2.0 璁稿彲璇併€?- EMailot 鍚嶇О銆丩ogo銆侀偖瀹濆舰璞″強鐣岄潰瑙嗚璁捐鐗堟潈涓庤蒋浠舵敞鍐屾潈鍒╃敱椤圭洰浣滆€呬繚鐣欙紱琛嶇敓鍝佺墝涓嶅緱鏆楃ず瀹樻柟鑳屼功銆傝瑙?`TRADEMARKS.md`銆?
Apache-2.0 鏄蒋浠惰鍙紝涓嶄細鎺堜簣鍟嗘爣鏉冿紝涔熶笉鏀瑰彉瀵归」鐩晫闈㈠瑙傘€丩ogo銆佸搧鐗屽悕绉板拰鍘熷垱瑙嗚鍏冪礌鐨勭嫭绔嬫潈鍒┿€?
### 鍚堣涓庡畨鍏ㄦ彁绀?
- 涓嶅緱鐢ㄤ簬鏈粡鎺堟潈鐨勫瀮鍦鹃偖浠躲€侀挀楸笺€佽瘓楠楁垨渚电姱闅愮鐨勬椿鍔ㄣ€?- 閬靛畧 CAN-SPAM銆丟DPR銆佷釜浜轰俊鎭繚鎶ゆ硶锛圥IPL锛夊強鐩爣鍦板尯閫傜敤鐨勬硶瑙勩€?- 浣跨敤鍓嶅彇寰楁帴鏀惰€呯殑閫傚綋鎺堟潈锛屽苟鎻愪緵鏈夋晥閫€璁㈡柟寮忋€?- API Key 鍜?SMTP/IMAP 瀵嗙爜鍙繚瀛樺湪鏈満閰嶇疆锛屼笉搴旀彁浜ゅ埌 Git銆?- 瀵瑰叕寮€鐖彇鐨勬暟鎹潵婧愩€佹巿鏉冦€侀鐜囬檺鍒跺拰涓汉淇℃伅鏈€灏忓寲璐熻矗銆?
---

## English

### Overview

**EMailot** is an open-source workbench for LLM-assisted email outreach and business partner research. It is currently a public testing and basic-design release intended for debugging and community collaboration.

Features include:

- Company list import, deduplication, editing and export
- AI research Agent with multi-turn tool calling
- Website, Bing and browser-assisted crawling
- HTML email composition and AI styling
- SMTP/IMAP email workflows
- Windows portable packages and offline browser packaging

An automated commercial partner discovery and follow-up edition is planned.

### Quick Start

#### Windows portable release

1. Extract the portable ZIP completely.
2. Double-click `鍙屽嚮鍚姩_閭偣澶?bat`.
3. The workbench opens at `http://127.0.0.1:3789`.

Use `鏃犻粦妗嗗惎鍔╛閭偣澶?vbs` if you prefer a silent launcher.

#### Run from source

```bat
python -m venv .venv
.venv\Scripts\activate
python -m pip install -r requirements.txt
python bridge_server.py
```

Open `http://127.0.0.1:3789`.

Optional Playwright support:

```bat
python -m pip install playwright
python -m playwright install chromium
```

### Licensing

Source code is licensed under **Apache License 2.0**. You may use, modify and distribute it for commercial purposes subject to the license terms.

The EMailot name, logo, "Youbao" mascot, software appearance and related visual assets remain the rights of the project authors. Apache-2.0 grants patent and copyright permissions for the source code but does not grant trademark rights or rights to the original visual/brand assets.

### Responsible Use

- Do not use EMailot for spam, phishing, fraud or unauthorized data collection.
- Follow CAN-SPAM, GDPR, PIPL and applicable local regulations.
- Obtain consent where required and provide a working unsubscribe mechanism.
- Never commit API keys or email credentials.
- Review the licensing and terms of every crawled source.

---

## Detailed Documentation

- [涓枃浣跨敤鏁欑▼](docs/QUICKSTART.zh-CN.md)
- [English Quick Start](docs/QUICKSTART.en.md)
- [Contributing Guide](CONTRIBUTING.md)
- [Apache-2.0 License](LICENSE)
- [Trademark and Visual Asset Notice](TRADEMARKS.md)

## V3.0 鏍稿績鍗囩骇
1. **鍏ㄦ柊楂樿鲸璇嗗害瀹犵墿褰㈣薄銆岄偖瀹濄€?*锛氬師鍒?SVG 椋炵考淇″皝灏忎俊浣匡紙钃濈櫧閭樊甯?+ 鍙戝厜澶╃嚎 + 鍔ㄦ€佹墤鑵惧弻缈?+ 鐪ㄧ溂琛ㄦ儏锛夛紝鐐瑰嚮灞曞紑浠诲姟杩涘害涓?Token 缁熻銆?2. **涓撶敤浼佷笟璋冪爺 Agent 妗嗘灦**锛?   - 澶фā鍨?API 閰嶇疆鏀剁撼杩涢《閮ㄦ姌鍙犳娊灞夈€?   - 鏀寔鍗曡疆鏁伴噺閰嶇疆銆佸熀浜庡凡鏈夎〃鏍煎叕鍙稿悕鐨?**涓ユ牸鍘婚噸 / 鏍告煡琛ュ叏 / 鏍告煡+鎷撳睍** 绛栫暐銆佸杞巻鍙插璇濅笌蹇嵎鎻愮ず鑺墖銆?   - 鏀寔 **銆岎煋?瀵煎嚭鎻愮ず璇嶏紙鍘诲叾浠?LLM 缃戦〉绔敤锛夈€?* 涓?**銆岎煋?绮樿创缃戦〉绔?LLM 缁撴灉鍏ヨ〃銆?*锛堣嚜鍔ㄨВ鏋?JSON/CSV 骞跺幓閲嶅悎骞讹級銆?3. **浼犵粺鐖櫕鍏ㄩ潰寮哄寲**锛?   - 鏀寔 **鑷敱瀹氬埗鎼滅储璇嶆潯**锛堝瓧娈靛悕 + 鍏抽敭璇嶏紝鍙殢鏃跺鍒狅級銆?   - 鏀寔鐩存帴 **瀵煎叆鍙湁鍏徃鐨勭┖琛ㄦ牸 (`.xlsx` / `.csv`)**锛屾寜璇嶆潯鎶撳彇骞惰嚜鍔ㄦ眹鎬荤敓鎴?**`澶囨敞`** 鍒椼€?   - 鍐呯疆榛戣壊 **瀹炴椂 Console 鎺у埗鍙?*锛岄€忔槑灞曠ず姣忎竴姝ユ悳绱㈠叧閿瘝銆侀摼鎺ュ懡涓€侀〉闈㈡姄鍙栦笌澶囨敞鐢熸垚銆?   - 鏀寔 **瀵煎嚭甯︽牱寮忕殑 Excel (`.xlsx`)** 涓?**CSV** 琛ㄦ牸銆?4. **鍐欎俊宸ヤ綔鍙帮細HTML 婧愪唬鐮佹ā寮?+ 鏍煎紡妫€鏌?+ AI 鏍峰紡鎺掔増**锛?   - 鏀寔 **鍙鍖?鈫?`</>` 婧愪唬鐮?* 涓€閿弻鍚戝垏鎹€?   - 鍐呯疆 **HTML 婧愪唬鐮佹牸寮忔鏌ュ櫒**锛堟鏌ユ湭闂悎鏍囩銆乣<script>/<iframe>` 鎷︽埅椋庨櫓銆佽鍐呮牱寮忋€佸彉閲忓崰浣嶇涓庡浘鐗囦綋绉級銆?   - 鍐呯疆 **AI 閭欢 HTML 鏍峰紡鎺掔増鍔╂墜**锛? 绉嶅晢鍔?鍖荤枟瑙嗚椋庢牸鍙€夛紝鏀寔瀵煎嚭鎻愮ず璇嶅幓缃戦〉绔敓鎴愭垨鐩存帴璋冪敤 API 鐢熸垚锛屼笉婊℃剰鎴栨姤閿欐椂鍙竴閿杺缁欐ā鍨嬭凯浠ｉ噸鍐欍€?
## V3.4 鏀跺彂绋冲畾鎬т慨澶?1. **淇鏀朵欢绠?`unknown encoding: unknown-8bit`**锛氬崌绾?`decode_str()`锛屽吋瀹?`unknown-8bit`銆乣gb2312`/`gbk`锛堣嚜鍔ㄦ寜 `gb18030` 瑙ｇ爜闃蹭贡鐮侊級鍙婄┖鍝嶅簲淇濇姢銆?2. **淇鍙戜欢鈥滄樉绀烘垚鍔熷嵈鏀朵笉鍒?浠呮敹鍒颁竴灏佲€濋殣鎮?*锛?   - 閭欢鏍煎紡鍗囩骇涓?`multipart/alternative`锛堥檮绾枃鏈洖閫€姝ｆ枃锛夛紝琛ラ綈鏍囧噯 `Date` 涓?`Message-ID` 閭欢澶淬€?   - 妫€鏌?`server.sendmail()` 杩斿洖鐨勯儴鍒嗘嫆鏀跺瓧鍏革紝涓嶅啀闈欓粯璇姤鎴愬姛銆?   - 鏀寔鎷嗗垎 `email` 鍒楀唴鐨勫涓偖绠卞湴鍧€锛岃秴鏃舵斁瀹借嚦 45 绉掑苟鍦ㄦ柇杩?瓒呮椂鏃惰嚜鍔ㄩ噸璇?1 娆°€?   - 榛樿鍙戦€侀棿闅旇皟鏁翠负 10 绉掞紙鍏煎杈撳叆 `0`锛夛紝骞跺吋瀹?`Email` / `EMAIL` / `閭` / `鎶勯€乣 鍒楀悕銆?
## V3.5 Agent 寮虹害鏉熴€佹彁绀鸿瘝娑﹁壊涓庡绔欑偣棰濆害杞崲鍗囩骇
1. **4 绉?Agent 妯″紡浠ｇ爜绾у己鍒剁敓鏁?*锛?   - `dedup`锛堜弗鏍煎幓閲嶏級锛氬悗绔笌鍓嶇鍙屽眰鎷︽埅宸叉湁鍏徃锛屽彧鏂板鏂板叕鍙搞€?   - `verify`锛堟牳鏌?鐭宸叉湁锛夛細灏嗗綋鍓嶈〃鏍肩湡瀹炵簿绠€鍐呭浼犵粰妯″瀷锛?*涓ョ鏂板浠讳綍鏂板叕鍙?*锛屽厑璁镐慨姝ｉ敊璇瓧娈靛苟鏀寔 `clear_fields` 娓呯┖閿欏瓧娈点€?   - `clean`锛堝垹闄?娓呮礂琛ㄦ牸锛夛細妯″瀷杩斿洖鐨?`delete_companies` 浼?*鐪熷疄鍒犻櫎瀵瑰簲琛?*锛屽悓鏃舵嫤鎴秺鏉冩柊澧烇紱琛ㄦ牸琛屽熬鏂板鎵嬪姩 `馃棏锔廯 鍒犻櫎鎸夐挳銆?   - `both`锛堟牳鏌?+ 鍒犻櫎 + 鎷撳睍锛夛細鍏ㄥ姛鑳藉崗鍚屻€?2. **鏂板銆屸湪 娑﹁壊鎻愮ず璇嶃€嶆寜閽?*锛氳皟鐢ㄥぇ妯″瀷 API 灏嗗彛璇寲闇€姹傛敼鍐欎负绗﹀悎褰撳墠妯″紡绾︽潫鐨勭簿鍑嗘彁绀鸿瘝锛堟敮鎸佷竴閿?`鈫?杩樺師`锛夈€?3. **API 璋冪敤涓?JSON 瀹归敊鍔犲浐**锛氬吋瀹?`/v1`銆乣/v3`銆乣/v4`銆乣/v1beta/openai` 绛夊悇绉嶅畼鏂瑰強涓浆鍦板潃锛岃嚜鍔ㄨ繃婊?`<think>...</think>` 鎬濊€冨潡锛屼慨澶嶅熬閫楀彿 JSON 涓?`response_format` 涓嶅吋瀹规姤閿欍€?4. **澶氱珯鐐圭埇铏?+ 娴忚鍣ㄧ櫥褰曟€?+ 姣忔棩鍏嶈垂棰濆害杞崲**锛?   - 鏀寔閰嶇疆涓庢帓搴?`瀹樼綉+Bing`銆乣鐖变紒鏌銆乣浼佹煡鏌銆乣澶╃溂鏌銆乣鍥藉浼佷笟淇＄敤鍏ず`銆乣鑷畾涔夌珯鐐筦銆?   - 姣忎釜绔欑偣璁板綍姣忔棩宸茬敤娆℃暟/鍏嶈垂涓婇檺锛堣法澶╄嚜鍔ㄦ竻闆讹級锛岃秴棰濇垨閬囧埌闄愭祦鎻愮ず鑷姩鍒囨崲涓嬩竴绔欑偣銆?   - 鍙€夊弻鍑昏繍琛?`install_browser_crawler.bat`锛圠inux/macOS 杩愯 `./install_browser_crawler.sh`锛夊畨瑁?`playwright`锛屽嵆鍙湪鎸佷箙鍖?Chrome/Edge 绐楀彛涓墜鍔ㄧ櫥褰曞苟澶嶇敤 Cookie锛涢亣鍒颁汉鏈洪獙璇佹垨鐧诲綍澧欐椂浼氭殏鍋滅瓑寰呬汉宸ュ鐞嗘垨涓€閿垏鎹㈢珯鐐广€?
## V3.6 鐪熷疄娴忚鍣ㄨ嚜鍔ㄥ寲鎺ュ叆 Agent锛團unction Calling 宸ュ叿璋冪敤鐗堬級
1. **灏?Playwright 娴忚鍣ㄦ搷浣滃皝瑁呬负鏍囧噯 Agent Tools**锛氬ぇ妯″瀷鍦ㄥ璇濅腑鍙嚜涓诲喅绛栬皟鐢細
   - **闈欐€佽仈缃戝伐鍏?*锛堝厤鐧诲綍銆佹棤闇€ Playwright锛夛細`search_web_bing`锛堝甫鍏徃鏍稿績璇嶈繃婊わ級銆乣fetch_url_static`锛堣交閲忔彁鍙栭偖绠?鐢佃瘽/鑱旂郴椤甸摼鎺ワ級銆?   - **鐪熷疄娴忚鍣ㄥ伐鍏?*锛堥渶瀹夎鍙€夌粍浠?`playwright`锛夛細`crawl_company_site`锛堟煡璇㈢埍浼佹煡/浼佹煡鏌?澶╃溂鏌?鍥藉鍏ず/鑷畾涔夌珯鐐瑰苟閬靛畧姣忔棩鍏嶈垂棰濆害锛夈€乣browser_open_url`銆乣browser_click`銆乣browser_fill_and_submit`銆乣browser_scroll`銆乣browser_get_state`銆?2. **鍘熺敓 Function Calling + JSON ReAct 鑷姩鍥為€€**锛氬吋瀹规敮鎸?`tools` 鐨勬ā鍨嬶紙DeepSeek-chat / GPT-4o / Qwen / Claude 绛夛級浠ュ強涓嶆敮鎸佸師鐢?`tools` 鐨勪腑杞珯/妯″瀷锛涜嚜鍔ㄤ繚鐣欐帹鐞嗘ā鍨嬬殑 `reasoning_content` 涓?4 妯″紡浠ｇ爜绾у己绾︽潫銆?3. **寮傛浠诲姟杞 + 瀹炴椂宸ュ叿杞ㄨ抗 + 浜哄伐鎺ョ鏆傚仠**锛?   - 鏂板 `/api/agent/tools`銆乣/api/agent/start`銆乣/api/agent/status/<id>`銆乣/api/agent/resume/<id>`銆乣/api/agent/stop/<id>`銆?   - 鑱婂ぉ妗嗗唴瀹炴椂灞曠ず褰撳墠姝ユ暟涓庡伐鍏疯皟鐢ㄨ建杩癸紙瀹屾垚鍚庢姌鍙犲綊妗ｏ紝涓嶆薄鏌撲笂涓嬫枃锛夛紝鍙充笅瑙掋€岄偖瀹濄€嶅悓姝ヨ繘搴︺€?   - 閬囧埌鐧诲綍澧欐垨婊戝潡楠岃瘉鏃惰嚜鍔ㄦ殏鍋滐紝鏀寔鍦ㄧ晫闈㈢偣鍑?**銆屸渽 宸插畬鎴愶紝閲嶈瘯褰撳墠鎿嶄綔銆?/ 銆屸彮锔?璺宠繃姝ゆ缁х画銆?/ 銆屸徆 鍋滄銆?*銆?   - Agent 璋冪敤 `crawl_company_site` 浼氳嚜鍔ㄥ悓姝ユ墸鍑忓苟鏇存柊銆屼紶缁熺埇铏€嶉潰鏉块噷鐨勭珯鐐规瘡鏃ュ厤璐归搴︼紝鏃ュ織鍚屾鍐欏叆瀹炴椂 Console銆?
## V3.7 涓婁笅鏂囨竻鐞嗕慨澶嶃€佸唴鑱旇〃鏍肩紪杈戙€佺埇铏洿杩炰笌 JSON 鏂囦欢瀵煎叆
1. **淇娓呯┖瀵硅瘽鍚庝笂涓嬫枃鎸囩ず鏉℃畫鐣欓棶棰?*锛歚renderAgentChat()` 鍦ㄧ┖鍘嗗彶鍒嗘敮涔熶細寮哄埗鍒锋柊 `renderContextMeter()` 涓庨偖瀹濅綑棰濓紝骞舵竻绌?`lastRawAgentPrompt` 涓庢鼎鑹茶繕鍘熺姸鎬侊紱鍦ㄤ笂涓嬫枃鏉′腑閫忔槑灞曠ず銆岀粨鏋滆〃 X 瀹?路 鍙戜欢琛?Y 瀹躲€嶏紝骞舵柊澧?**`鍚彂浠惰〃鍘婚噸`** 寮€鍏炽€?2. **娓呯悊榛樿绀轰緥鍏徃鍚嶇О**锛氬皢鐖櫕鍗犱綅鎻愮ず銆佸揩鎹疯姱鐗囥€佸伐鍏锋弿杩板強瀵煎嚭鐨?CSV 妯℃澘涓殑娴嬭瘯浼佷笟鍚嶇О缁熶竴鏇挎崲涓?**`绀轰緥鍏徃A` / `绀轰緥鍏徃B`**銆?3. **缁撴灉鎬昏〃鏀寔鐩存帴鍦ㄧ嚎缂栬緫**锛氭瘡涓崟鍏冩牸鍙洿鎺ョ偣鍑昏緭鍏ャ€佷慨鏀广€佸垹闄ゅ苟鑷姩闃叉姈淇濆瓨锛涙柊澧?**`锛?鏂板涓€琛宍 / `锛?鏂板鍒梎 / 琛ㄥご `脳` 鍒犲垪 / 鍗曡 `馃暦锔廯 閫佺埇铏?*銆?4. **鎵撻€氳〃鏍?鈫?鐖櫕鐩磋繛**锛氫紶缁熺埇铏柊澧?**`馃搵 杞藉叆缁撴灉鎬昏〃`** 涓?**`馃摠 杞藉叆鍙戜欢琛ㄦ牸`**锛岀粨鏋滄€昏〃鏂板 **`馃暦锔?閫佸幓鐖櫕`**锛涙枃鏈涓虹┖鏃剁偣鍑诲紑濮嬬埇鍙栦篃浼氭彁绀轰竴閿浇鍏ョ幇鏈夎〃鏍笺€傛敼涓烘寜瑙勮寖鍖栧叕鍙稿悕鍖归厤琛屾暟鎹紝閬垮厤鍒犳敼琛屽悗閿欎綅銆?5. **鍏ㄦ祦绋嬫敮鎸佺洿鎺ラ€夋嫨 JSON 鏂囦欢瀵煎叆**锛氬悗绔?`/parse-table` 鍘熺敓鏀寔 `.json`锛堝吋瀹规暟缁勩€佸寘瑁瑰璞′笌 `delete_companies`锛夛紱`馃摜 瀵煎叆/绮樿创 JSON 缁撴灉` 寮圭獥鏂板 **`馃搨 閫夋嫨 JSON / CSV / Excel 鏂囦欢`**锛屼笖 `鍐欎俊宸ヤ綔鍙癭銆乣缁撴灉鎬昏〃`銆乣浼犵粺鐖櫕` 鍏ㄩ儴鏀寔鐩存帴閫夋嫨 `.json` 鏂囦欢銆?
## V3.8 楠岃瘉鏆傚仠璇烦杩囦慨澶嶄笌鎵归噺浜у嚭/Token 浼樺寲
1. **澶氱淮搴︿汉鏈洪獙璇?/ 鐧诲綍寮圭獥妫€娴嬶紙涓嶅啀璇垽璺宠繃锛?*锛?   - 璋冩暣妫€娴嬩紭鍏堢骇涓?**`浜烘満楠岃瘉 (captcha) 鈫?鐧诲綍澧?寮圭獥 (need_login) 鈫?涓ユ牸棰濆害鑰楀敖 (quota_exceeded)`**銆?   - 绉婚櫎椤甸潰瀵艰埅鏍忓父椹昏瘝锛坄"寮€閫歏IP"`銆乣"鍗囩骇VIP"`銆乣"浼氬憳涓撲韩"`銆乣"鍏嶈垂鏌ョ湅娆℃暟"`锛夛紝閬垮厤姝ｅ父椤甸潰鎴栭獙璇侀〉琚彁鍓嶈鍒や负 `quota_exceeded` 鑰岃烦杩囥€?   - 鏀惧楠岃瘉涓庣櫥褰曟鏂囬暱搴﹂槇鍊硷紝骞舵柊澧?**URL/鏍囬鍏抽敭璇嶃€佽法婧?`iframe`锛堟瀬楠?鑵捐闃叉按澧?闃块噷浜戞粦鍧?鏄撶浘/Cloudflare 绛夛級涓庡彲瑙佸脊绐?DOM 閫夋嫨鍣ㄦ娴?*锛屽悓鏃跺湪鎵撳紑绌虹櫧椤垫椂澧炲姞浜屾绛夊緟銆?   - Agent 宸ュ叿鏉℃柊澧?**`鐤戜技棰濆害涔熸殏鍋渀** 鍙€夊紑鍏筹紝榛樿鍏抽棴锛涘紑鍚悗閬囧埌鐤戜技棰濆害鎻愮ず涔熶細鏆傚仠绛変綘纭銆?2. **淇銆孴oken 鏆存定浣嗙粨鏋滃彧鍑?1 瀹躲€?*锛?   - 鏂板 **`prune_old_tool_messages()`**锛氭瘡姝ヨ皟澶фā鍨嬪墠鑷姩灏嗘洿鏃╄疆娆＄殑鍘嗗彶宸ュ叿蹇収鍘嬬缉涓虹簿绠€鎽樿锛堝墺绂昏繃鏈熺殑 22 鏉￠摼鎺ャ€佽緭鍏ユ銆佹寜閽拰澶ф姝ｆ枃锛夛紝鍗曟蹇収涓婇檺浠?3,400 瀛楃鏀剁揣鑷?2,000 瀛楃锛屾樉钁楅檷浣庡姝ョ疮璁?Token 娑堣€椼€?   - 閲嶆瀯鎵归噺璋冪爺绛栫暐锛氬湪 `dedup` / `both` 妯″紡涓嬪紩瀵兼ā鍨嬨€屽厛鎵归噺鍒楀嚭 >= N 瀹跺€欓€夊叕鍙?鈫?鍐嶅苟琛?tool_calls 鏍告煡 鈫?缂洪偖绠变篃鍏堝叆琛ㄧ暀绌烘敞鏄庡緟琛ャ€嶏紝閬垮厤姝荤绗?1 瀹惰€楀敖姝ユ暟鍚庡彧杈撳嚭 1 鏉★紱榛樿鏈€澶ф鏁颁粠 `6` 璋冧负 `8`锛堜笂闄?`16`锛夈€?   - 鑱婂ぉ鎽樿涓庨粦鑹?Console 鏃ュ織鏂板 **姣忔 Token 澧為噺** 涓?**鐩爣 N 瀹?/ 鏈疆瀹炲緱 M 瀹?* 缁熻銆?
## V3.9 Bing 绮惧噯鐖櫕閲嶆瀯銆佹悳绱㈡鎶樺彔鎶藉眽涓庨槻璋冭瘯妯″紡鐧诲綍淇
1. **褰诲簳淇 Bing 闈欐€佺埇铏壘涓嶅埌閭鐨勯棶棰?*锛?   - 鏂板 **`decode_bing_redirect_url()`**锛氳嚜鍔ㄨВ鐮?`bing.com/ck/a?...&u=a1<base64>` 璺宠浆閾炬帴锛屼笉鍐嶈鐩綍绔欒繃婊よ鏉€锛屼篃涓嶅啀鍗″湪 Bing JS 璺宠浆椤点€?   - 鏂板 **瀹樼綉鑷姩娣辨寲娴佹按绾?*锛氬彧瑕佹壘鍒板€欓€夊畼缃戯紝鑷姩鎶撳彇棣栭〉骞惰拷韪?`鑱旂郴鎴戜滑 / Contact / 鍏充簬 / About / 鍟嗗姟鍚堜綔` 瀛愰〉锛堟渶澶?4 椤碉級锛屾湭鍙戠幇鑱旂郴瀛愰摼鏃跺啀鎺㈡祴 `/contact`銆乣/contact.html`銆乣/contactus`銆乣/about`銆?   - 寮哄寲 **鍏ㄩ〉闈㈤偖绠辨彁鍙栵紙`extract_emails_from_html`锛?*锛氭敮鎸?`<a href="mailto:...">`銆丆loudflare `data-cfemail` 鍔犲瘑閭銆乣[at]/(at)/锛坅t锛塦 娣锋穯鍐欐硶锛屽苟鎸夊畼缃戝煙鍚嶅拰鍟嗗姟鍓嶇紑锛坄sales`/`info`/`bd`/`contact`/`ir`锛夋櫤鑳芥帓搴忋€?   - 鏀寔 **澶氭ā绯婅瘝缁勫尮閰?*锛氬崟涓瘝鏉℃敮鎸佺敤 `|` / `,` / `/` 濉啓澶氫釜妯＄硦璇嶏紙濡?`鑱旂郴鎴戜滑 | 閭 | contact | mailto`锛夛紝鑷姩鎷嗗垎澶氱粍鐭煡璇㈠苟杈呬互 `site:瀹樼綉鍩熷悕` 鍙?360 澶囩敤妫€绱紱鍙€夊紑鍚€屽畼缃戝姩鎬佹覆鏌撳厹搴曘€嶅鐞?Vue/React 绌哄３椤甸潰銆?2. **鐖櫕鎼滅储妗嗘敮鎸佹娊灞夊紡鎶樺彔**锛氬皢銆岀洰鏍囧叕鍙稿垪琛ㄤ笌鑷畾涔夋ā绯婅瘝鏉°€嶄笌銆岀埇鍙栫珯鐐广€佺函鍑€鐧诲綍涓庡厤璐归搴︺€嶅皝瑁呬负涓や釜甯﹀疄鏃舵憳瑕佽兌鍥婄殑鎶樺彔鎶藉眽锛屽苟鎻愪緵 **`鈫?涓€閿敹璧锋悳绱㈤厤缃甡**銆?3. **褰诲簳瑙ｅ喅浼佹煡鏌ョ櫥褰曞け璐ョ殑涓ゅぇ闂**锛?   - **銆岃鍏抽棴璋冭瘯妯″紡鍐嶇櫥褰曘€?*锛氱偣鍑?**`馃攽 绾噣鐧诲綍`** 鏀逛负鍚姩鏈満鍘熺敓 Chrome/Edge锛堥浂 Playwright銆侀浂 `--enable-automation`銆侀浂璋冭瘯绔彛锛夋墦寮€ `browser_profile/` 瀹屾垚鐧诲綍锛屽苟璁板綍鎵€鐢ㄦ祻瑙堝櫒鍐呮牳锛圕hrome/Edge 涓ユ牸瀵归綈閬垮厤 Cookie 鍔犲瘑涓嶅吋瀹癸級锛汸laywright 鐖彇鍚姩鏃跺惎鐢?`ignore_default_args=["--enable-automation"]`銆乣no_viewport=True` 涓庡弽妫€娴嬫敞鍏ヨ剼鏈€?   - **`Page.goto: Target page, context or browser has been closed`**锛氭柊澧?`_get_page()` 瀛樻椿鎺㈡祴涓?`_run_with_recovery()` 鏂繛鑷姩閲嶅缓閲嶈瘯锛屽苟鍦ㄧ函鍑€鐧诲綍绐楀彛鏈叧闂椂寮圭獥鎻愮ず涓€閿叧闂繚瀛?Cookie銆?
## V3.10 鍙嶈皟璇曟嫤鎴粫杩囷紙disable-devtool锛変笌涓ユ牸鐩稿叧鎬ф牎楠岋紙闆朵贡濉偖绠憋級
1. **褰诲簳缁曡繃浼佹煡鏌?鐖变紒鏌ャ€岃鍏抽棴娴忚鍣ㄧ殑璋冭瘯绐楀彛鍐嶈闂〉闈紒銆?*锛?   - 璇ユ嫤鎴簮鑷綉椤电 `disable-devtool` 鑴氭湰鍒╃敤 Playwright 鐨?CDP (`Runtime.enable`) 瑙﹀彂 `console.log`/`console.table` 搴忓垪鍖栭櫡闃便€乣Function("debugger")` 瀹氭椂闄烽槺涓?`outerWidth` 宸€兼娴嬶紝闅忓悗閫氳繃 `innerHTML` 閲嶅啓椤甸潰銆?   - V3.10 鍦?`BrowserWorker` 娉ㄥ叆 5 灞傞槻鎶わ細
     1) 椤甸潰鑴氭湰鎵ц鍓嶆帴绠?`console.log/table/info/debug/dir/clear` 绛夋柟娉曚负鏃犲壇浣滅敤绌哄嚱鏁帮紙骞朵吉瑁?`[native code]`锛夛紝褰诲簳娑堥櫎 CDP 搴忓垪鍖栭櫡闃憋紱
     2) 鎷︽埅 `Function("debugger")` 瀹氭椂鍙嶈皟璇曪紱
     3) 褰掍竴鍖?`window.outerWidth / outerHeight`锛?     4) 鎷︽埅浼佸浘鎶?`innerHTML` / `document.write` 閲嶅啓涓恒€岃鍏抽棴娴忚鍣ㄧ殑璋冭瘯绐楀彛銆嶇殑璋冪敤骞跺睆钄?`window.close()`锛?     5) 閫氳繃 Playwright `context.route()` 鎷︽埅澶栭儴 `disable-devtool` / `devtools-detector` 鑴氭湰銆?2. **鏉滅粷 Bing 鏈姄鍒版椂涔卞～鏃犲叧缃戠珯閭锛堝 `v.mail.163.com`锛?*锛?   - 褰诲簳绉婚櫎 `[鏀惧鍖归厤]`锛堜笉鍐嶄繚鐣欎笉鍚紒涓氭牳蹇冭瘝鐨勬棤鍏虫悳绱㈢粨鏋滐級锛?   - 灏嗕紒涓氭牳蹇冭瘝鐩稿叧鎬ц繃婊ゆ彁鍓嶅埌鎻愬彇鎽樿閭/鐢佃瘽涔嬪墠锛岄伩鍏嶄粠琚涪寮冪粨鏋滀腑婕忔彁閭锛?   - 灏侀攣鎵€鏈夐偖绠辨湇鍔″晢涓庨潪浼佷笟闂ㄦ埛锛坄126.com`銆乣163.com`銆乣yeah.net`銆乣188.com`銆乣mail.*`銆乣v.mail.*`銆乣vip.*`銆乣qiye.*` 绛夛級浠ュ強闂ㄦ埛瀹㈡湇閭锛坄kf@163.com`銆乣vip@188.com` 绛夛級锛?   - 瀹樼綉鑱旂郴椤佃拷韪弗鏍奸攣瀹?*鍚屼富鍩熷悕**锛岀Щ闄ゅ娉涚殑 `"mail"` 鍖归厤璇嶏紝鏉滅粷璺ㄧ珯璺冲埌 `v.mail.163.com`锛?   - 鏂板**缃戦〉绾т紒涓氱浉鍏虫€ч棬绂侊紙`page_matches_company`锛?*锛氭姄鍙栧埌鐨勭綉椤垫爣棰?姝ｆ枃蹇呴』瀹為檯鎻愬強鐩爣浼佷笟鏍稿績璇嶏紙濡?`鑿佺泭鍖荤枟` / `鑿佺泭`锛夛紝鍚﹀垯鏁撮〉涓㈠純锛岀粷涓嶄贡濉粬浜洪偖绠便€?
## 涓€閿暣鍚堟墦鍖呰剼鏈紙鍚?Playwright 鎻掍欢鍏嶅畨瑁呭垎鍙戯級
涓鸿В鍐崇粓绔敤鎴蜂笉浼氬畨瑁?Python / Playwright 鐨勭棝鐐癸紝鐩綍鍐呮柊澧?**`build_all_in_one.bat`**锛圵indows锛変笌 **`build_all_in_one.sh`**锛圠inux/macOS锛夛細
1. **妯″紡 1锛氭爣鍑嗙豢鑹插厤瀹夎鐗堬紙鎺ㄨ崘锛岀害 90鈥?30 MB锛?*锛氬皢 Python 杩愯鏃躲€佹墍鏈変緷璧栦笌 **Playwright 鎻掍欢鍙?Node 椹卞姩** 鎵撳寘涓虹豢鑹茬洰褰曞苟鑷姩鍘嬬缉鎴?`release\閭偣澶歘V3.10_缁胯壊鍏嶅畨瑁呯増.zip`锛涜繍琛屾椂鑷姩澶嶇敤鐢ㄦ埛鐢佃剳鑷甫鐨?Edge/Chrome锛屽惎鍔ㄥ揩涓旀棤闇€浠讳綍瀹夎姝ラ銆?2. **妯″紡 2锛氬畬鍏ㄧ绾垮叏閲忕増锛堢害 280鈥?60 MB锛?*锛氳繛鍚?**绂荤嚎 Chromium 娴忚鍣ㄥ唴鏍?(`pw-browsers`)** 涓€骞舵墦鍖呰繘缁胯壊鐩綍锛宍bridge_server.py` 涓庡惎鍔ㄨ剼鏈潎鑷姩璇嗗埆 `pw-browsers`锛屾柇缃?鏃?Chrome 鐢佃剳涔熻兘寮€绠卞嵆鐢ㄣ€?3. **妯″紡 3锛氬崟鏂囦欢 EXE 鐗堬紙绾?80鈥?10 MB锛?*锛氭墦鍖呬负鍗曚釜 `YouDianDuo.exe`锛堝唴缃?Playwright 椹卞姩锛屽鐢ㄦ湰鏈?Chrome/Edge锛夈€?