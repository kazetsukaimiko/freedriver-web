package io.freedriver.app.errors;

/**
 * A pending cap is full. That is either this subject's stored scheduled-switch rows, or a command
 * list whose delayed entries would take the house's stored pending set past
 * {@code ApplianceSchemas.MAX_PENDING}. Both answer the empty 429 with the pending-cap header.
 */
public class PendingCapException extends RuntimeException {
}
