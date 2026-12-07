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
