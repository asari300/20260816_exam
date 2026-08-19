"""PDF から本文を取り出す層。試験に依存しない。

このコーパスのPDFは素直に `page.get_text()` すると壊れる (ルビの混入・
壊れた ToUnicode CMap)。その手当てを `extract` と `glyphfix` に閉じ込めてある。
"""
