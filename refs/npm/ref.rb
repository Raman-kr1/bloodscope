require 'json'; require 'psych'
class H < Psych::Handler
  attr_reader :o
  def initialize; @o="+STR\n"; end
  def e(s) s.gsub("\\"){"\\\\"}.gsub("\0"){"\\0"}.gsub("\a"){"\\a"}.gsub("\b"){"\\b"}.gsub("\t"){"\\t"}.gsub("\n"){"\\n"}.gsub("\r"){"\\r"}.gsub("\e"){"\\e"} end
  def p(a,t) (a ? " &#{a}" : '')+(t ? " <#{t}>" : '') end
  def start_document(v,t,i) @o << "+DOC#{i ? '' : ' ---'}\n" end
  def end_document(i) @o << "-DOC#{i ? '' : ' ...'}\n" end
  def scalar(v,a,t,pl,q,s) @o << "=VAL#{p(a,t)} #{{1=>':',2=>"'",3=>'"',4=>'|',5=>'>'}[s]||':'}#{e(v)}\n" end
  def alias(a) @o << "=ALI *#{a}\n" end
  def start_sequence(a,t,i,s) @o << "+SEQ#{s==2 ? ' []' : ''}#{p(a,t)}\n" end
  def end_sequence; @o << "-SEQ\n" end
  def start_mapping(a,t,i,s) @o << "+MAP#{s==2 ? ' {}' : ''}#{p(a,t)}\n" end
  def end_mapping; @o << "-MAP\n" end
  def end_stream; @o << "-STR\n" end
end
STDOUT.write JSON.generate(JSON.parse(STDIN.read).map{|s| h=H.new; begin; Psych::Parser.new(h).parse(s); h.o; rescue Psych::SyntaxError=>x; "ERR #{x.problem}"; end})
