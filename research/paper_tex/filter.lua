-- Email drafts (block quotes) become shaded boxes; code blocks become breakable Verbatim.
function BlockQuote(el)
  local out = { pandoc.RawBlock('latex', '\\begin{emailbox}') }
  for _, b in ipairs(el.content) do table.insert(out, b) end
  table.insert(out, pandoc.RawBlock('latex', '\\end{emailbox}'))
  return out
end
function CodeBlock(el)
  return pandoc.RawBlock('latex', '\\begin{Verbatim}[breaklines,breakanywhere,fontsize=\\footnotesize,frame=leftline,framerule=1.5pt,rulecolor=\\color{ink!20},xleftmargin=6pt]\n' .. el.text .. '\n\\end{Verbatim}')
end
