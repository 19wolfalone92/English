package com.wolfie.english;

import java.util.concurrent.ScheduledExecutorService;
import java.util.concurrent.ScheduledFuture;
import java.util.concurrent.TimeUnit;
import java.util.concurrent.atomic.AtomicBoolean;

/** One-shot native GEC deadline. The caller must fence the expiry action by operation identity. */
final class GecDeadline implements AutoCloseable {
    static final long LIMIT_MS=90_000L;
    private final AtomicBoolean armed=new AtomicBoolean(true);
    private final ScheduledFuture<?> timer;
    GecDeadline(ScheduledExecutorService scheduler,long delayMs,Runnable expiry){
        if(delayMs<=0)throw new IllegalArgumentException("Deadline must be positive");
        timer=scheduler.schedule(()->{if(armed.compareAndSet(true,false))expiry.run();},delayMs,TimeUnit.MILLISECONDS);
    }
    @Override public void close(){armed.set(false);timer.cancel(false);}
}
