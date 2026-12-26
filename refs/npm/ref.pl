use utf8; no warnings; use Encode;
while(<STDIN>){chomp; my($p,$s)=map{decode('UTF-8',pack('H*',$_))} split /\|/,$_,-1; my $r;
 eval{ local $SIG{ALRM}=sub{die "t"}; my $re=qr/$p/a; 
  if($s=~$re){ my @b=map{length(encode('UTF-8',substr($s,0,$_)))}0..length($s); $r=join ' ',map{defined $-[$_]?"$b[$-[$_]]-$b[$+[$_]]":'-'}0..$#+ } else {$r='none'} 1}
 or do{ my $m=$@; $m=~s/\n.*//s; $r="ERR $m"}; print encode('UTF-8',$r),"\n"}
