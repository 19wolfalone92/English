package com.wolfie.english;
import org.junit.Test;
import java.util.concurrent.*;
import java.util.concurrent.atomic.AtomicInteger;
import java.util.concurrent.atomic.AtomicReference;
import static org.junit.Assert.*;
public class GecDeadlineTest {
 @Test public void actualExpiryExecutesExactlyOnce()throws Exception{
  ScheduledThreadPoolExecutor s=new ScheduledThreadPoolExecutor(1);AtomicInteger n=new AtomicInteger();CountDownLatch done=new CountDownLatch(1);
  try(GecDeadline d=new GecDeadline(s,10,()->{n.incrementAndGet();done.countDown();})){
   assertTrue(done.await(2,TimeUnit.SECONDS));d.close();s.submit(()->{}).get(2,TimeUnit.SECONDS);assertEquals(1,n.get());
  }finally{s.shutdownNow();}
 }
 @Test public void completedOperationCancelsPendingTimer()throws Exception{
  ScheduledThreadPoolExecutor s=new ScheduledThreadPoolExecutor(1);s.setRemoveOnCancelPolicy(true);AtomicInteger n=new AtomicInteger();
  try{GecDeadline d=new GecDeadline(s,10000,n::incrementAndGet);assertEquals(1,s.getQueue().size());d.close();d.close();assertEquals(0,s.getQueue().size());assertEquals(0,n.get());}finally{s.shutdownNow();}
 }
 @Test public void staleCallbackCannotKillSuccessorWhenIdentityFenced()throws Exception{
  ScheduledThreadPoolExecutor s=new ScheduledThreadPoolExecutor(1);Object lock=new Object(),old=new Object(),next=new Object();AtomicReference<Object> active=new AtomicReference<>(old);CountDownLatch entered=new CountDownLatch(1);AtomicInteger killed=new AtomicInteger();
  try{GecDeadline d;synchronized(lock){d=new GecDeadline(s,1,()->{entered.countDown();synchronized(lock){if(active.get()==old)killed.incrementAndGet();}});assertTrue(entered.await(2,TimeUnit.SECONDS));active.set(next);}d.close();s.submit(()->{}).get(2,TimeUnit.SECONDS);assertEquals(0,killed.get());}finally{s.shutdownNow();}
 }
 @Test public void productionLimitIsBounded(){assertEquals(90000L,GecDeadline.LIMIT_MS);}
 @Test(expected=IllegalArgumentException.class) public void rejectsInvalidLimit(){ScheduledThreadPoolExecutor s=new ScheduledThreadPoolExecutor(1);try{new GecDeadline(s,0,()->{});}finally{s.shutdownNow();}}
}
