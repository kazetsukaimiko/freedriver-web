package io.freedriver.dashboard.commandlists.impl.jackson;

/** A list POST body the strict reader refused. */
public class InvalidCommandListException extends RuntimeException {

    public InvalidCommandListException(String message) {
        super(message);
    }

    public InvalidCommandListException(String message, Throwable cause) {
        super(message, cause);
    }
}
