### KB-47 and F-275 corrected: what held the last build's folder was not found

A second Build of the same map stopped at the same last step with no copy of the folder under way, so the first
account (another program copying its files) does not hold. [KB-47](../../KNOWN-BUGS.md) and
[F-275](../../research/findings-register.md) now say what was seen: the folder's rename refused for some minutes
while no file in it was open, its inner folder could be renamed, no process had it as its current directory and no
process of the user held a handle on it; then allowed again. The cause in the tools is the same (the move aside is
neither guarded nor tried again), and the workaround is to build once more a little later.

- Checked: rename tests of the folder by hand, the files opened with no sharing, and listings of the processes'
  current directories and open file handles. Nothing in the tools changed.
