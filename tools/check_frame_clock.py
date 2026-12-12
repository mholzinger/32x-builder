#!/usr/bin/env python3
"""Guard the shared frame clock against the two compiler bugs that have
frozen it four times.

The symptom is always the same and always misleading: shared.frame_count
stops advancing, so every frame-paced effect freezes while the game keeps
running. It reads as a content or rendering regression, so investigations
bisect game commits for hours. It is neither.

Two separate causes, two separate guards here:

  1. sh-elf GCC 15.2 at -O2 -flto jump-threads m_main's control flow and
     bypasses the increment entirely. Held off by -fno-thread-jumps on the
     release SH-2 flags.
  2. GCC 15 reuses the stack slot holding the folded SHARED_UC
     cache-through address inside m_main's large gameplay function, so the
     increment writes through a stale pointer. Held off by doing the
     increment in the noipa out-of-line shared_advance_frame(), never
     inline in a gameplay function.

Both fixes are invisible: neither leaves a failing test behind when it is
lost, reverted, or (2026-12-06 to 2026-12-11) never committed at all. A
build from a tree carrying the fix works while a clean build of the very
same commit does not, which is what makes this so expensive to chase.

Run with no arguments for the source checks. Pass --lst to also prove the
symbol survived into a linked ROM; `make release` does this automatically.
"""

import argparse
import pathlib
import re
import sys

ROOT = pathlib.Path(__file__).resolve().parent.parent

# The clock may only be incremented inside this one routine.
CLOCK_OWNER = 'sh_src/shared.c'
HELPER = 'shared_advance_frame'

# SHARED_UC->frame_count++ / ++shared.frame_count / shared.frame_count += 1
CLOCK = r'(?:SHARED_UC\s*->|shared\s*\.)\s*frame_count'
BUMP = re.compile(rf'(?:{CLOCK}\s*(?:\+\+|\+=))|(?:\+\+\s*{CLOCK})')

FAILURES = []


def fail(message):
    FAILURES.append(message)


def check_increment_is_isolated():
    """Nobody but shared.c may touch the clock, least of all m_main."""
    for path in sorted((ROOT / 'sh_src').rglob('*.[ch]')):
        relative = path.relative_to(ROOT).as_posix()
        if relative == CLOCK_OWNER:
            continue
        for number, line in enumerate(path.read_text().splitlines(), 1):
            if BUMP.search(line):
                fail(f'{relative}:{number}: the frame clock is incremented '
                     f'inline here. GCC 15 can spill the SHARED_UC address '
                     f'into a reused stack slot and freeze the clock. Call '
                     f'{HELPER}() instead.')


def check_helper_is_out_of_line():
    """The fix is worthless if the compiler is allowed to inline it back."""
    path = ROOT / CLOCK_OWNER
    if not path.exists():
        fail(f'{CLOCK_OWNER} is missing')
        return
    text = path.read_text()
    if f'{HELPER}(void)' not in text:
        fail(f'{CLOCK_OWNER}: {HELPER}() is gone. Without it the clock '
             f'increment lands back in a gameplay stack frame.')
        return
    definition = text.index(f'{HELPER}(void)')
    preamble = text[max(0, definition - 400):definition]
    if 'noipa' not in preamble:
        fail(f'{CLOCK_OWNER}: {HELPER}() has lost its noipa attribute. '
             f'Inlined back into the caller, it reintroduces the spill.')


def check_thread_jumps_flag():
    """Recurrence 1: -O2 -flto threads straight past the increment."""
    makefile = (ROOT / 'Makefile').read_text()
    for line in makefile.splitlines():
        stripped = line.strip()
        if stripped.startswith('release:') and 'SHEXTRA' in stripped:
            if '-fno-thread-jumps' not in stripped:
                fail('Makefile: the release SH-2 flags have lost '
                     '-fno-thread-jumps. sh-elf GCC 15.2 at -O2 -flto '
                     'jump-threads past the frame clock increment.')
            return
    fail('Makefile: could not find the release SHEXTRA flags to check for '
         '-fno-thread-jumps.')


def check_linked_symbol(lst):
    """Prove the routine is a real symbol in the ROM that was just built."""
    path = pathlib.Path(lst)
    if not path.exists():
        fail(f'{lst}: symbol listing not found, cannot verify the linked ROM')
        return
    if HELPER not in path.read_text():
        fail(f'{lst}: _{HELPER} is not in the linked ROM. The frame clock '
             f'increment was inlined or optimised away; every frame-paced '
             f'effect in this build is frozen.')


def main():
    parser = argparse.ArgumentParser(description=__doc__,
                                     formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--lst', help='nm listing from a release build '
                                      '(rom/backrooms.lst)')
    arguments = parser.parse_args()

    check_increment_is_isolated()
    check_helper_is_out_of_line()
    check_thread_jumps_flag()
    if arguments.lst:
        check_linked_symbol(arguments.lst)

    if FAILURES:
        print('frame clock guard FAILED', file=sys.stderr)
        for failure in FAILURES:
            print(f'  {failure}', file=sys.stderr)
        print('\nBackground: devdoc or git log for '
              '"Keep the shared frame clock out of the gameplay stack frame".',
              file=sys.stderr)
        return 1
    print('frame clock guard ok')
    return 0


if __name__ == '__main__':
    sys.exit(main())
