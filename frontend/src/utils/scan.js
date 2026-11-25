// The phone's built-in code reader (Chrome on Android); other phones search instead.
export function canScan() {
	return "BarcodeDetector" in window && !!navigator.mediaDevices?.getUserMedia;
}
