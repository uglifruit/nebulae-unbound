/*
14_display: starts the companion display (docs/DISPLAY.md). Not an instrument: your audio input passes straight
through, so the module stays usable while you test the screen.

  At load   copies the stick's display/ folder to RAM, writes display_report.txt to the stick, and starts the
            display program (lowest priority, its own core). Three high blips = the display is running;
            one low tone = it failed (the report says why). With no display/ on the stick (or no stick) it
            restarts the card's copy instead (firmware uf2_11 keeps one in /home/alarm/display/); the report
            then goes to the stick if one is in, else to /dev/shm.
  After     load any other instrument: the display keeps running and follows it (its labels, help pages and
            CS-5-4 position), until you power off. Load 14_display again to restart it with new files.
  Blend     output level of the pass-through.

Needs on the stick: the display/ folder from the repo (display/start.sh, nebdisplay.py, nd_*.py, infofiles.py,
fonts/, info/), or firmware uf2_11's copy of it on the card. Plug the screen in and switch it on before powering
the module.
*/
~dispCmd = {
	var sh = "m=0; grep -q ' /mnt/memory ' /proc/mounts || { mount /dev/sda1 /mnt/memory && m=1; }; "
		++ "if [ -f /mnt/memory/display/start.sh ]; then cp /mnt/memory/display/start.sh /dev/shm/nd_start.sh; "
		++ "M=$m sh /dev/shm/nd_start.sh; "
		// uf2_11: no display/ on the stick: the card's copy (the stick, if mounted, still gets the report)
		++ "elif [ -f /home/alarm/display/start.sh ]; then cp /home/alarm/display/start.sh /dev/shm/nd_start.sh; "
		++ "O=/dev/shm/display_report.txt; grep -q ' /mnt/memory ' /proc/mounts && O=/mnt/memory/display_report.txt; "
		++ "USB=/dev/shm SRC=/home/alarm/display OUT=$O M=0 sh /dev/shm/nd_start.sh; r=$?; "
		++ "[ $m = 1 ] && umount /mnt/memory; exit $r; "
		++ "else [ $m = 1 ] && umount /mnt/memory; exit 3; fi";
	"sh -c " ++ sh.shellQuote
};
~dispLevel = 1;

OSCdef(\dispBlend, { |msg|
	~dispLevel = msg[1];
	if(~dispThru.notNil, { ~dispThru.set(\amp, msg[1]) });
}, '/neb/blend', recvPort: 3000);

s.waitForBoot({
	SynthDef(\dispThru, { |amp = 1|
		Out.ar(0, SoundIn.ar([0, 1]) * amp.lag(0.05));
	}).add;
	SynthDef(\dispBlip, { |freq = 1320, dur = 0.1|
		Out.ar(0, (SinOsc.ar(freq) * EnvGen.kr(Env.perc(0.005, dur), doneAction: 2) * 0.2) ! 2);
	}).add;
	s.sync;
	~dispThru = Synth(\dispThru, [\amp, ~dispLevel]);
	"DISPLAY starting the companion display".postln;
	~dispResult = ~dispCmd.value.systemCmd;      // a few seconds; the report goes to the stick
	("DISPLAY start.sh exit " ++ ~dispResult).postln;
	fork {
		if(~dispResult == 0, {
			3.do { Synth(\dispBlip, [\freq, 1320]); 0.15.wait };
		}, {
			Synth(\dispBlip, [\freq, 220, \dur, 0.8]);
		});
	};
});
