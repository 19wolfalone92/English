package com.wolfie.english;

import java.util.function.BooleanSupplier;

/** A renderer's write lease; close and writes are serialized, and closure is irreversible. */
final class RendererWriteGate {
    private volatile boolean open=true;
    boolean isOpen(){return open;}
    synchronized boolean write(BooleanSupplier operation){return open&&operation.getAsBoolean();}
    synchronized void close(){open=false;}
}
