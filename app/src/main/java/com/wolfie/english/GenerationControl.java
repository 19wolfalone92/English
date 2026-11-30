package com.wolfie.english;
/** One generation ticket spans queue admission, hashing and native execution.
 * Cancellation is never reset by the worker after a user has cancelled. */
public final class GenerationControl {
    public static final class Ticket {private boolean cancelled,started;private Ticket(){}}
    private Ticket active;
    public synchronized Ticket prepare(){if(active!=null)throw new IllegalStateException("Generation already active");return active=new Ticket();}
    public synchronized void start(Ticket ticket){if(ticket==null||active!=ticket||ticket.started)throw new IllegalStateException("Invalid generation ticket");ticket.started=true;}
    public synchronized void cancel(){if(active!=null)active.cancelled=true;}
    public synchronized boolean wasCancelled(Ticket ticket){return ticket==null||ticket.cancelled;}
    public synchronized boolean isCancelled(){return active==null||active.cancelled;}
    public synchronized void finish(Ticket ticket){if(active==ticket)active=null;}
}
