import com.wolfie.english.GenerationControl;
import java.util.concurrent.*;
public class GenerationControlHostTest {
 static int n;static void check(boolean b){if(!b)throw new AssertionError("case "+n);n++;}
 static void rejects(Runnable r){try{r.run();throw new AssertionError("expected rejection");}catch(IllegalStateException e){n++;}}
 public static void main(String[] args)throws Exception{
  var c=new GenerationControl();check(c.isCancelled());c.cancel();var a=c.prepare();check(!c.isCancelled());rejects(c::prepare);c.cancel();c.start(a);check(c.isCancelled());rejects(()->c.start(a));c.finish(a);check(c.isCancelled());
  var b=c.prepare();check(!c.isCancelled());c.finish(a);check(!c.isCancelled());rejects(()->c.start(a));c.start(b);var t=new Thread(c::cancel);t.start();t.join();check(c.isCancelled());c.finish(b);
  for(int i=0;i<1000;i++){var ticket=c.prepare();var barrier=new CyclicBarrier(2);var f=CompletableFuture.runAsync(()->{try{barrier.await();c.cancel();}catch(Exception e){throw new RuntimeException(e);}});barrier.await();c.start(ticket);f.get();if(!c.isCancelled())throw new AssertionError("lost cancellation");c.finish(ticket);}check(c.isCancelled());
  var old=c.prepare();check(!c.wasCancelled(old));c.cancel();c.finish(old);var current=c.prepare();check(c.wasCancelled(old));check(!c.wasCancelled(current));check(c.wasCancelled(null));c.finish(current);
  System.out.println("PASS "+n+" assertions + 1000 concurrent start/cancel races; host lifecycle only");
 }
}
