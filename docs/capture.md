# Four-player TV benchmark

Keep recordings unchaptered unless the user explicitly requests chapters.

For every future Bato Minecraft gameplay recording, start Batocera recording
just before J1 enters the world. Include J1 loading, each profile selection,
J2–J4 joining and all terrain ramps in one continuous video. Count the
two full minutes of simultaneous movement separately, after J4 has loaded.
Do not start the recording at WALK_READY. Allow extra startup time.

Show the compact FPS overlay in J1's view throughout. Activate it once as
soon as the first world HUD is available (F3 or Hotkey + Select from hidden).
Check that it is visible before adding guests. Avoid full debug overlays.
For a fresh automatic probe, use CompactDebug.toggle(mc.debugEntries, true)
once on first player arrival. Record the time offsets of each join and walk
start relative to the file, and verify audio, duration and video playback.

Use the actual output GPU for hardware encoding. On the tested machine the
RX 9070 XT drove the TV and automatic detection initially picked the iGPU.
Verify device mapping on each boot. Preserve system recording settings.
The previous tv2 script starts too late and must not be used unchanged.

### Avoid the idle cap during synthetic input

Couchcraft.handleControllerJoins calls Minecraft's onInputReceived for
active pads. Direct ClientInput injection skips this path. While a test
driver is actively walking, report its input to the frame limiter just
like the pad handler does. Leave real idle behavior and options untouched.
Log getFramerateLimit(), getThrottleReason() and the actual presentation
mode for each phase. Reject active-play benchmarks showing SHORT_AFK
(30 FPS after 60 seconds) or LONG_AFK (10 FPS after 600 seconds).
The earlier two TV walks did not log this flag and are not reliable
measurements of maximum four-player throughput.
