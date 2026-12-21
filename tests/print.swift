import PDFKit
import Foundation
guard let doc = PDFDocument(url:URL(fileURLWithPath:CommandLine.arguments[1])), let page = doc.page(at:0) else { exit(1) }
print(doc.pageCount, page.bounds(for:.mediaBox))
let txt = page.string ?? ""
try txt.write(toFile:CommandLine.arguments[2],atomically:true,encoding:.utf8)
for key in ["Orange Polska", "AS5617", "AS32934", "WhatsApp", "AS714", "AS8075", "AS15169", "AS16509", "AS2906", "AS13335", "AS29535","X2-C", "Access router A", "IP/MPLS core routers", "Autonomous systems & BGP", "A0–B0", "E1", "DNSSEC","Network services & costs"] { print(key,txt.contains(key)) }
