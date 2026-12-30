# Rental pages (5 languages), ready-made code

Files: manifest-alquiler.json (address, title, description, form texts per language), pages/<lang>/rental.head.html (page HEAD code), rental.body.html (first HTML block T123: header + hero + list), rental.body-2.html (second T123: anchor + footer). Clipboard helper: clip.ps1 in the folder C:\Users\Dell Mini\Todo\mi-patin-tilda (if missing, copy file text another way; do not read the files into your own context).

Per page, block order: T123 (body) -> native form block -> T123 (body-2).
Form block: copy the form block from live page /contacto (page editor: copy block, paste on new page), keep style, but leave only two fields: name and phone, texts from manifest form (title, descr, fields, button, success, agree). Phone mask by language: es +34, en +44, ru +7, ua +380, fr +33. Receiver: only the existing one (id f3f88c3209473bbcb3aa46214ef9d0a3). Give the form block the anchor name solicitud is already in body-2 (a link with id solicitud) so the hero button scrolls to it.
Page settings: address from manifest (no leading slash; en is en/rental), title + description from manifest, paste HEAD code. Facebook/share image: reuse the one of the contact page of the same language. Set T123 padding top/bottom 0. No other page is touched. Publish only these pages. Never publish all.
Brand rule: the name of the new rental project must not appear anywhere.
