package io.freedriver.dashboard.commandlists;

import io.freedriver.architecture.LayeringTest;

/**
 * The Java layering rules and API quality rules 1 to 4 for this module.
 * Domain exceptions live beside the reader. The Mongo store throws none of its own.
 */
class ArchitectureTest extends LayeringTest {

    @Override
    protected String exceptionPackage() {
        return "io.freedriver.dashboard.commandlists.impl.jackson";
    }
}
