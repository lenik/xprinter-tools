# Vendor programming references

Local copies used while implementing `xprinter-tools` TSPL/EZD support for XP-T461E.

| File | Source |
|------|--------|
| `TSPL_TSPL2_Programming_Manual_3.0.pdf` | TSC TSPL/TSPL2 Programming Manual 3.0 |
| `31-0000001-00_tspl_tspl2_programming_3_0.pdf` | Same family (TSC fs.tscprinters.com) |
| `tspl_tspl2_programming_2014.pdf` / `_2009.pdf` / `tspl_programming_1998.pdf` | Historical TSPL manuals |
| `芯烨条码打印机编程手册.pdf` | Xprinter barcode/TSPL programming (芯烨) |
| `佳博标签打印机编程手册tspl v1.0.6.pdf` / `v1.0.8.pdf` | Gprinter TSPL variants |
| `zd100series-…-proman-en.pdf` | Zebra reference (related label languages) |

Official cutter syntax (TSPL2):

```
SET CUTTER OFF | BATCH | <pieces>
```

- `OFF` — disable cutter  
- `BATCH` — cut once at end of the print job  
- `<pieces>` — cut every N labels (`1` = every label)  

There is **no** `SET CUTTER ON`. Older notes that mention ON are wrong for TSPL2.

Useful URLs:

- https://www.xprinter.net/companyfile/57.html — 芯烨条码系列产品编程手册  
- https://fs.tscprinters.com/system/files/31-0000001-00_tspl_tspl2_programming_3_0.pdf  
- https://github.com/littlecxm/tspl-manual — curated TSPL manual collection  
