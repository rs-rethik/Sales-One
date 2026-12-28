import { onBeforeUnmount, ref } from "vue";

// Speaking a search instead of typing it, with the browser's own speech recognition (Chrome sends
// the sound to Google to turn it into text; Safari uses Apple's). Firefox has none: the mic is hidden.
const Recognition = window.SpeechRecognition || window.webkitSpeechRecognition;

export const canListen = Boolean(Recognition);

// Indian English: names, places and item codes the way the sales team says them
const LANGUAGE = "en-IN";

const PROBLEMS = {
	"not-allowed": "Allow the microphone to search by voice.",
	"service-not-allowed": "Allow the microphone to search by voice.",
	"audio-capture": "No microphone was found.",
	network: "Voice search needs the internet. Try again.",
	"no-speech": "Nothing was heard. Tap the mic and speak.",
};

const DICTATION_PROBLEMS = {
	...PROBLEMS,
	"not-allowed": "Allow the microphone for this site to dictate.",
	"service-not-allowed": "Allow the microphone for this site to dictate.",
	network: "Dictation needs the internet. Try again.",
};

// useVoice(onText): start() listens once; onText gets the words as they are heard, then the final
// ones. A search box reads them like typed text.
export function useVoice(onText) {
	const listening = ref(false);
	const error = ref("");
	let recognition = null;

	function start() {
		if (!Recognition || listening.value) return;
		error.value = "";
		recognition = new Recognition();
		recognition.lang = LANGUAGE;
		recognition.interimResults = true;
		recognition.maxAlternatives = 1;
		recognition.onresult = (event) => {
			const words = [...event.results].map((r) => r[0].transcript).join("");
			// a spoken search ends with no full stop
			onText(words.trim().replace(/[.?!]+$/, ""));
		};
		recognition.onerror = (event) => {
			if (event.error !== "aborted")
				error.value = PROBLEMS[event.error] || "Voice search didn't work. Try again.";
		};
		recognition.onend = () => {
			listening.value = false;
			recognition = null;
		};
		listening.value = true;
		recognition.start();
	}

	function stop() {
		recognition?.stop();
	}

	function toggle() {
		if (listening.value) stop();
		else start();
	}

	onBeforeUnmount(() => recognition?.abort());
	return { listening, error, start, stop, toggle };
}

// Dictating a longer text: it listens until it is stopped, through the pauses between sentences.
// useDictation(onText): onText gets everything heard since start(), as it is heard. One phrase at a
// time, started again after each: Android repeats words when it is asked to go on by itself.
export function useDictation(onText) {
	const listening = ref(false);
	const error = ref("");
	let recognition = null;
	let heard = "";

	function start() {
		if (!Recognition || listening.value) return;
		error.value = "";
		heard = "";
		listening.value = true;
		listen();
	}

	function listen() {
		const mine = new Recognition();
		recognition = mine;
		mine.lang = LANGUAGE;
		mine.interimResults = true;
		mine.maxAlternatives = 1;
		let phrase = "";
		mine.onresult = (event) => {
			phrase = [...event.results]
				.map((r) => r[0].transcript)
				.join("")
				.trim();
			onText([heard, phrase].filter(Boolean).join(" "));
		};
		mine.onerror = (event) => {
			// silence after some words is the end of the note, not a problem
			const quiet = event.error === "aborted" || (event.error === "no-speech" && heard);
			if (!quiet)
				error.value =
					DICTATION_PROBLEMS[event.error] || "Dictation didn't work. Try again.";
			listening.value = false;
		};
		mine.onend = () => {
			if (recognition !== mine) return;
			recognition = null;
			heard = [heard, phrase].filter(Boolean).join(" ");
			// it ended with nothing heard: starting again would go on for ever
			if (listening.value && phrase) listen();
			else listening.value = false;
		};
		try {
			mine.start();
		} catch {
			recognition = null;
			listening.value = false;
			error.value = "Dictation didn't work. Try again.";
		}
	}

	function stop() {
		listening.value = false;
		recognition?.stop();
	}

	onBeforeUnmount(() => {
		listening.value = false;
		recognition?.abort();
		recognition = null;
	});
	return { listening, error, start, stop };
}
