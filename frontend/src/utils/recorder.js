import { computed, onBeforeUnmount, ref } from "vue";

// Records a voice note with the phone's own recorder (MediaRecorder).
export const canRecord = Boolean(window.MediaRecorder && navigator.mediaDevices?.getUserMedia);

// the server refuses a longer one (sales_one/notes.py, MAX_SECONDS)
export const MAX_SECONDS = 300;

// MP4 first: every phone plays it. Older Androids record only WebM, which older iPhones can't play.
const FORMATS = [
	"audio/mp4;codecs=mp4a.40.2",
	"audio/webm;codecs=opus",
	"audio/mp4",
	"audio/ogg;codecs=opus",
];
const PROBLEMS = {
	NotAllowedError: "Allow the microphone for this site to record.",
	NotFoundError: "No microphone was found.",
	NotReadableError: "Another app is using the microphone. Close it and try again.",
};

// useRecorder(): start() and stop(); then `voice` is { blob, url, seconds } until drop().
export function useRecorder() {
	const recording = ref(false);
	const starting = ref(false);
	const seconds = ref(0);
	const voice = ref(null);
	const error = ref("");
	let recorder = null;
	let stream = null;
	let timer = null;
	let gone = false;

	async function start() {
		if (!canRecord || recording.value || starting.value) return;
		drop();
		error.value = "";
		starting.value = true;
		try {
			const opened = await navigator.mediaDevices.getUserMedia({
				audio: { channelCount: 1, echoCancellation: true, noiseSuppression: true },
			});
			// the page was left while the phone asked for the microphone
			if (gone) return opened.getTracks().forEach((track) => track.stop());
			stream = opened;
			begin();
		} catch (e) {
			release();
			error.value = PROBLEMS[e?.name] || "The recording didn't start. Try again.";
		} finally {
			starting.value = false;
		}
	}

	function begin() {
		const mimeType = FORMATS.find((format) => MediaRecorder.isTypeSupported(format));
		const options = mimeType ? { mimeType } : {};
		// speech is clear at this rate, and five minutes stay near 1 MB on a weak signal
		if (mimeType?.includes("opus")) options.audioBitsPerSecond = 32000;
		const parts = [];
		const mine = new MediaRecorder(stream, options);
		recorder = mine;
		const from = Date.now();
		const passed = () => Math.min((Date.now() - from) / 1000, MAX_SECONDS);
		let length = 0;
		mine.ondataavailable = (event) => event.data.size && parts.push(event.data);
		mine.onstop = () => {
			release();
			recording.value = false;
			if (gone) return;
			const blob = new Blob(parts, { type: mine.mimeType || mimeType || "audio/mp4" });
			if (!blob.size) {
				error.value = "Nothing was recorded. Try again.";
				return;
			}
			voice.value = {
				blob,
				url: URL.createObjectURL(blob),
				seconds: Math.max(1, Math.round(length || passed())),
			};
		};
		mine.onerror = () => stop();
		// a call or another app took the microphone: keep what there is
		stream.getAudioTracks()[0].onended = () => stop();
		mine.start(1000);
		recording.value = true;
		seconds.value = 0;
		timer = setInterval(() => {
			seconds.value = Math.floor(passed());
			if (passed() >= MAX_SECONDS) stop();
		}, 250);
		finish = () => (length = passed());
	}

	let finish = () => {};
	function stop() {
		if (recorder?.state !== "recording") return;
		finish();
		recorder.stop();
	}

	function release() {
		clearInterval(timer);
		stream?.getTracks().forEach((track) => track.stop());
		stream = null;
	}

	function drop() {
		if (voice.value) URL.revokeObjectURL(voice.value.url);
		voice.value = null;
	}

	onBeforeUnmount(() => {
		gone = true;
		stop();
		release();
		drop();
	});
	const left = computed(() => MAX_SECONDS - seconds.value);
	return { recording, starting, seconds, left, voice, error, start, stop, drop };
}

// 83 → "1:23"
export function clock(seconds) {
	const whole = Math.max(0, Math.floor(seconds || 0));
	return `${Math.floor(whole / 60)}:${String(whole % 60).padStart(2, "0")}`;
}
