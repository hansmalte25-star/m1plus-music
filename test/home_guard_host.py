#!/usr/bin/env python3
"""Exercise the Home crash guard and kill switches with a temporary host filesystem."""

from pathlib import Path
import subprocess
import tempfile


ROOT = Path(__file__).resolve().parents[1]
PREAMBLE = r'''
#include <assert.h>
#include <fcntl.h>
#include <stdio.h>
#include <string.h>
#include <sys/stat.h>
#include <unistd.h>
#include "home.h"
#define RET_OK 0

/* Preserve the production path constants and confine all I/O to the fixture. */
static const char *local(const char *path) {
    assert(strncmp(path, "/mnt/", 5) == 0 && !strstr(path + 5, ".."));
    return path + 5;
}

static int (*clear)(const void *);
static int timer_fails;
static int timer_add(int (*callback)(const void *), void *ctx, int delay) {
    assert(!ctx && delay == CLEAR_MS);
    if (timer_fails) return 0;
    clear = callback;
    return 1;
}

#define open(path, flags, mode) open(local(path), flags, mode)
#define access(path, mode) access(local(path), mode)
#define mkdir(path, mode) mkdir(local(path), mode)
#define unlink(path) unlink(local(path))
#define rename(src, dst) rename(local(src), local(dst))
'''
CHECKS = r'''
int main(void) {
    assert(mkdir(DATA_DIR, 0700) == 0 && mkdir("/mnt/mmc", 0700) == 0);

    hm_arm();
    assert(hm_ready() && hs.state == H_ARMED && clear && set_read(MARKER, 0) == '1');
    assert(clear(NULL) == RET_OK && hs.state == H_PROVEN && !hm_exists(MARKER));

    const char *switches[] = {KILL_SD, KILL_DATA};
    for (unsigned i = 0; i < sizeof switches / sizeof switches[0]; ++i) {
        assert(home_write_atomic(switches[i], "1\n") == 0);
        clear = NULL;
        hm_arm();
        assert(home_off() && !hm_ready() && !clear && !hm_exists(MARKER));
        assert(unlink(switches[i]) == 0);
    }

    hm_arm();
    assert(hm_exists(MARKER) && clear);
    clear = NULL;
    hm_arm();
    assert(!hm_ready() && !clear && !hm_exists(MARKER) && set_read(BAD_NOTE, 0) == '1');
    assert(set_read(START_FILE, 0) == '0');
    hm_arm();
    assert(!hm_ready() && !clear && !hm_exists(MARKER));

    assert(unlink(BAD_NOTE) == 0);
    assert(home_write_atomic(MARKER, "1\n") == 0 && mkdir(BAD_NOTE ".tmp", 0700) == 0);
    hm_arm();
    assert(!hm_ready() && !clear && hm_exists(MARKER) && !hm_exists(BAD_NOTE));
    assert(unlink(MARKER) == 0);

    timer_fails = 1;
    hm_arm();
    assert(!hm_ready() && !clear && !hm_exists(MARKER));
    puts("PASS: clean boot and clear, both kill switches, crash fallback, sticky note, "
         "failed note write and failed timer registration");
    return 0;
}
'''


def main():
    home = (ROOT / 'patch/home.c').read_text()
    start = home.index('enum { H_NEW')
    guard = home[start:home.index('static void hm_grid(int show);', start)]
    with tempfile.TemporaryDirectory() as directory:
        fixture = Path(directory)
        source = fixture / 'guard.c'
        executable = fixture / 'guard'
        source.write_text(PREAMBLE + guard + CHECKS)
        subprocess.run(['cc', '-std=c11', '-Wall', '-Wextra', '-Werror',
                        '-I', str(ROOT / 'patch'), str(source), '-o', str(executable)], check=True)
        subprocess.run([executable], cwd=fixture, check=True)


if __name__ == '__main__':
    main()
