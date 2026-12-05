package io.freedriver.app.errors;

/**
 * The house has a roster row and a fresh appliance snapshot, and it has never stored a scheduled
 * snapshot. The list route answers 409 with no entity and publishes nothing.
 */
public class NeverScheduledException extends RuntimeException {
}
