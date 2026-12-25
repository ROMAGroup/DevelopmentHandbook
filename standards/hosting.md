# Databases and hosting

For anything of ROMA's that stays running, answers a network or keeps a
database: Dashboard, Rivet, and a SourceControl server once there is one. Code
that guards or parses is in [secure-code.md](secure-code.md), shipping in
[deploys.md](deploys.md).
Take what fits the program; say in the pull request what doesn't and why.
Attack and load a test copy with made-up data, never a live service.

## Let in
1. **Every wait and every pile has an end:** connections, handshake, headers,
   body, answer, queue, memory, disk. When it is full, say "busy" and when to
   try again. *Test:* half-sent requests, and answers nobody reads.
2. **Share it out.** Each address, person, token and repository gets a part,
   never all, and the owner's work and the health check keep places of their
   own. *Test:* fill it as a stranger, then sign in as someone else.
3. **Count before the work, and refuse before the database.** Seen in
   Dashboard: a thousand guesses at once all passed a limit of eight, because
   each was counted after its slow check. *Test:* send them together.
4. **A limit must not become the attack.** Seen: strangers' wrong passwords
   locked the owner out. *Test:* flood, then come as the owner.
5. **Know what an address is.** An office shares one IPv4; an IPv6 /48 is one
   customer or many, so count strictly by /64 and loosely by /48. Believe a
   forwarded address only from your own proxy.
6. **Slow work leaves the request path:** hashing, exports, calls to others.

## Read and write
7. **SQLite:** one writer behind a queue that ends, a few read-only
   connections beside it, WAL, a busy timeout, foreign keys on. No read stays
   open for long, or the log grows without end.
8. **What belongs together is one transaction,** its history line too.
   Changing what someone else changed since is refused, not overwritten.
9. **Lists and exports have a limit or are streamed.** Every frequent query
   has an index: look at its plan with a year of made-up data. Whatever goes
   out whole and grows with history stops everybody one day.
10. **A job is taken for a limited time,** with a number that a late worker
    no longer holds. Doing it twice does no harm; it waits longer after each
    failure, and gives up where someone sees it. One bad job, or one busy
    repository, never stops the rest.

## Keep
11. **A backup is made by the database's own backup,** or a snapshot of the
    whole volume, never by copying the files of one that runs. It counts
    once it was restored and checked, and it lives on another machine. Take
    one before a migration ([deploys.md](deploys.md)).
12. **A restore brings back old rights.** Before it answers again, end the
    sessions and tokens that were taken away since. Killed halfway, it leaves
    the old data or the new, never a mix.
13. **A database from a newer version is refused, not opened.**
14. **Files are for the service's own user only,** and secrets are never in
    the database's plain text: keep a hash where that is enough. Two keys
    work at once while one is replaced.
15. **What is kept for how long is written down.** Deleting real data is the
    studio lead's decision.

## Run
16. **Alive and ready are two questions.** Ready means it can write, has disk
    left and its worker moves. *Test:* fill the disk, stop the worker.
17. **A stop finishes what runs,** on SIGTERM too, within a time limit, and
    puts the rest back. *Test:* `kill -9` in the middle, many times.
18. **Nobody gets in by default:** it listens on this machine only until told
    otherwise, runs as a user of its own, and has a firewall or VPN in front
    unless strangers are meant to reach it.

## Proof
Show each limit from outside: the numbers before and after, and the test that
fails when you take the limit away. Then a fresh agent attacks the finished
program, not the diff. What to do with a hole:
[security.md](security.md#a-hole-in-our-code).
