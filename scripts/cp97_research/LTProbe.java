import java.io.*;
import java.util.*;
import java.nio.charset.StandardCharsets;
import org.languagetool.JLanguageTool;
import org.languagetool.Languages;
import org.languagetool.rules.RuleMatch;
public class LTProbe {
 public static void main(String[] args) throws Exception {
  JLanguageTool lt=new JLanguageTool(Languages.getLanguageForShortCode("en-US"));
  BufferedReader in=new BufferedReader(new InputStreamReader(System.in,StandardCharsets.UTF_8));
  for(String line;(line=in.readLine())!=null;){
   String sentence=new String(Base64.getDecoder().decode(line),StandardCharsets.UTF_8);
   long t=System.nanoTime();
   List<RuleMatch> matches=lt.check(sentence);
   int grammar=0;List<String> ids=new ArrayList<>();
   for(RuleMatch m:matches){if(m.getRule().getLocQualityIssueType().name().equalsIgnoreCase("grammar")){grammar++;ids.add(m.getRule().getId());}}
   System.out.println(grammar+"\t"+matches.size()+"\t"+(System.nanoTime()-t)/1000000.0+"\t"+String.join(",",ids));
  }
 }
}
