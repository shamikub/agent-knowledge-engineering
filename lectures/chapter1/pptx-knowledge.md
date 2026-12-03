# 從 PPTX 萃取可追溯的知識

[文件解析](01-documents.md) · [本章導覽](intro.md)

投影片上的「2026 通過率 94%」可能由圖表資料、文字註記與圖例共同定義，講者備註還可能說明分母排除了哪些樣本。要回答「94% 怎麼算」，先保留各份證據，再把數值、條件與適用範圍組成可查證的主張。

## 方法 survey

| 方法 | 適用情境 | 驗證重點 |
|---|---|---|
| python-pptx + OOXML | 原生文字、表格、群組、圖表、備註 | 函式庫未涵蓋的物件回 XML 和關聯檔查找 |
| PowerPoint 或 LibreOffice → PDF／PNG | 核對版面、裁切、遮擋、圖例、背景與母片 | 字型、媒體和分頁可能因渲染器而異 |
| Tesseract／PaddleOCR + 表格結構模型 | 掃描表、截圖、小字標籤 | OCR 字框須對回列欄與頁面座標 |
| 視覺語言模型 + 局部裁切 | 示意圖、流程圖、跨區塊語意 | 每個節點、箭頭方向、數值與條件都需定位原圖 |
| 音訊轉錄、關鍵影格與人工覆核 | 錄影、動畫、複雜圖、證據衝突 | 保留時間區間，記錄缺失的外部資源 |

參考 [ECMA-376](https://ecma-international.org/publications-and-standards/standards/ecma-376/)、[python-pptx](https://python-pptx.readthedocs.io/en/latest/)、[LibreOffice 命令列](https://help.libreoffice.org/latest/en-US/text/shared/guide/start_parameters.html)、[Tesseract](https://tesseract-ocr.github.io/)、[PaddleOCR](https://github.com/PaddlePaddle/PaddleOCR)、[Table Transformer 與 GriTS](https://github.com/microsoft/table-transformer)、[Whisper](https://github.com/openai/whisper)。

## 每種物件怎麼還原

| 物件 | 抽取與驗證 |
|---|---|
| 文字、清單與超連結 | 保留段落、縮排、run、連結及座標。結合欄位與對齊推閱讀順序，保留原始物件順序供追查。 |
| 原生表格 | 保留列欄、合併跨度和空值。把儲存格接回多層表頭、單位和腳註。跨頁續表保留每段來源。 |
| Excel 貼上的表與截圖 | 可取得內嵌活頁簿時讀儲存格、公式及快取值。只有圖像時，先分格後 OCR，核對空白、負號、百分比和跨列標頭。 |
| 原生圖表 | 沿物件關聯找 chart XML，取系列、類別、快取及內嵌 workbook。保留軸、單位、堆疊、次軸、缺值與視覺註記。比較 workbook、快取及實際渲染，差異保留給覆核。 |
| 圖表截圖 | OCR 軸刻度與圖例，依標記位置估值。記錄估計區間與軸類型，核對對數軸、截斷軸、雙軸和顏色對應。 |
| 流程圖、SmartArt、群組與連接線 | 讀 SmartArt 關聯部件和原生 connector 端點。依群組 transform 換算座標，再核對箭頭方向、分支標籤和交叉線。缺少原生端點時，把影像推得的連線標為推論。 |
| 照片、地圖與示意圖 | 保存原始資產和實際顯示裁切。對局部 OCR，記錄標籤對應的地點或物件，並將圖說和指示箭頭連回原位置。 |
| 公式、代碼與特殊符號 | 優先保存公式 XML 或原始文字與換行，並用高解析裁切驗證上下標、括號、縮排與負號。 |
| 備註、批註、隱藏頁與替代文字 | 分開記錄來源和可見範圍。批註可能是提案，備註可能補足分母或例外，引用時保留語境。 |
| 母片、背景與版面配置 | 沿 slide → layout → master 關聯找繼承文字和圖示，對照渲染確認實際顯示。重複頁尾可共用證據。 |
| 動畫、影音、OLE 與外部連結 | 記錄可讀的 p:timing 資訊，有播放或錄影時抽取狀態、影格、字幕與逐字稿。保存外部目標和連結狀態，標記無法取得的內容。 |

## 實作一份可稽核的輸出

從 repo 根目錄執行。需要渲染時，可用 PowerPoint 匯出 PDF，或另裝 LibreOffice 與 Poppler 使用後兩行。

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install python-pptx
python lectures/chapter1/pptx-evidence.py deck.pptx > evidence.json
soffice --headless --convert-to pdf --outdir . deck.pptx
pdftoppm -r 180 -png deck.pdf slide
```

1. **盤點原件。** 保留 PPTX、雜湊、slide part 和附件。從 ppt/presentation.xml 的投影片清單沿 .rels 找實際目標。檔名序號可能與播放順序不同。
2. **建立兩份證據。** 範例程式產生文字、表格、圖表 part、備註與物件位置的初步清冊。渲染全頁對照視覺位置與可見範圍。群組內座標是局部 EMU，需套用父群組的縮放、位移與旋轉才能與頁面像素對齊。隱藏頁與動畫狀態需分別確認。
3. **補齊清冊。** 用上表逐項處理圖表資料、OCR、批註、媒體及跨頁關聯。以頁面與物件定位去重，保留原生值和辨識結果各自的來源。
4. **把證據組成主張。** 提取對象、值、時間、單位、條件與例外。附上每個欄位需要的證據。供檢索時連帶取回表頭、圖例及腳註。
5. **檢查遺漏。** 為每個物件記錄已處理、待覆核或來源缺失。將閱讀順序不明、原生值與畫面衝突等情況排入覆核。

例如第 4 頁的圖例和數列給出年度與通過率，備註界定分母。來源以文件雜湊和 slide part 所識別的版本為準。

```json
{
  "claim": "2026 年通過率為 94%，計算時排除續審案件",
  "year": 2026,
  "value": 94,
  "unit": "%",
  "exclusion": "續審案件",
  "evidence": [
    {"slide": 4, "shape_path": [12], "kind": "chart", "fields": ["year", "value", "unit"]},
    {"slide": 4, "kind": "speaker_notes", "quote": "排除續審案件", "fields": ["exclusion"]}
  ],
  "status": "verified"
}
```

## 手作核對一張圖表和一張表格截圖

**原生圖表。** 從清冊取 chart_part，用 unzip -p 讀該部件。對一般 category chart，逐個 c:ser 讀 c:tx、c:cat、c:val，以 c:pt 的 idx 對齊分類和數值，保留沒有點的索引；散點圖則讀 c:xVal 和 c:yVal。若有 c:externalData，沿 chart part 的 .rels 找 workbook，再依系列公式回查範圍。讀 c:numFmt、軸標題和頁面標籤判定 0.94 是否呈現為 94%。組合圖的系列要依所屬 plot 的 axId 對到正確刻度。將圖表標題、資料標籤和腳註存為獨立證據。

**表格截圖。** 從渲染圖裁切表格並保留座標。用下列指令取中文字框（需安裝相應語言包），再用框線或 Table Transformer 辨識列、欄和跨格範圍。把字框依重疊面積分派到格子，最後沿上方表頭向上追到完整欄名。若某格讀到「12」，仍要回看同欄的單位及上層表頭才能建立主張。將裁切座標加回頁面偏移，讓覆核者找到對應原圖。

```bash
tesseract table.png stdout -l chi_tra+eng --psm 11 tsv > table-ocr.tsv
```

## 練習與驗收

做一份四頁簡報，放入有跨欄表頭的原生表格、帶次軸的圖表及講者備註、含有方向標籤的流程圖、同一表格的截圖。手工建立答案，再比較「只抽文字」、「只看渲染圖」、「結合原生結構與渲染」三組輸出。

- 分開量文字 CER、表格 GriTS 或合併格跨度正確率、圖表數值與單位正確率、流程邊方向 F1。
- 以手工答案為分母計算關鍵知識召回率，再檢查有多少抽取的主張可由所引證據支持。
- 記錄缺失外部資產、無法讀出的模糊區段及渲染差異，逐項標示待覆核。原始檔沒有的上下文只能透過其他來源補足。
