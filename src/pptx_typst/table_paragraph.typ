// Use an explicit line box for imported editable DrawingML table paragraphs.
// Keep the source units distinct: an absolute pitch is not a font percentage.
#let PptxCellParagraph(
  font-size: 18pt, align: "left", first: false, last: false,
  line-kind: "percent", line-value: 100,
  before-kind: "points", before-value: 0,
  after-kind: "points", after-value: 0,
  body,
) = {
  let nominal-pitch = 1.2 * font-size
  let pitch = if line-kind == "points" { line-value * 1pt } else { nominal-pitch * line-value / 100 }
  // The preview approximates the Office automatic descent with the extra
  // 20% of the nominal line box. The exported file keeps source spacing.
  let descent = 0.2 * font-size
  let before = if first { 0pt } else if before-kind == "points" { before-value * 1pt } else { font-size * before-value / 100 }
  let after = if last { 0pt } else if after-kind == "points" { after-value * 1pt } else { font-size * after-value / 100 }
  let horizontal = if align == "right" { right } else if align == "center" { center } else { left }
  block(width: 100%, above: 0pt, below: 0pt)[
    #set text(top-edge: pitch - descent, bottom-edge: -descent)
    #set par(leading: 0pt, spacing: 0pt, justify: align == "justify")
    #pad(top: before, bottom: after)[
      #if body == [] { box(height: pitch, baseline: descent) } else { std.align(horizontal, body) }
    ]
  ]
}
