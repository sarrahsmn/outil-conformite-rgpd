function RawBlock(el)
  if el.format == "html" and el.text:match("saut de page") then
    return pandoc.RawBlock("html", '<div class="saut"></div>')
  end
end
