package com.wolfie.english;
import org.junit.Test;
import static org.junit.Assert.*;
import java.util.concurrent.atomic.AtomicInteger;
public class RendererWriteGateTest {
 @Test public void closedLeaseNeverExecutesWrite(){RendererWriteGate g=new RendererWriteGate();AtomicInteger calls=new AtomicInteger();assertTrue(g.write(()->{calls.incrementAndGet();return true;}));g.close();g.close();assertFalse(g.isOpen());assertFalse(g.write(()->{calls.incrementAndGet();return true;}));assertEquals(1,calls.get());}
 @Test public void failedWriteDoesNotCloseLease(){RendererWriteGate g=new RendererWriteGate();assertFalse(g.write(()->false));assertTrue(g.isOpen());assertTrue(g.write(()->true));}
}
