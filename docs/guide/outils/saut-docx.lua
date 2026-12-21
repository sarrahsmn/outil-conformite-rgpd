function RawBlock(el)
  if el.format == "html" and el.text:match("saut de page") then
    return pandoc.RawBlock("openxml", '<w:p><w:r><w:br w:type="page"/></w:r></w:p>')
  end
end
