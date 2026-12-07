<template>
	<!-- see-through, so the wallpaper runs under it as in WhatsApp -->
	<footer class="safe-bottom relative shrink-0">
		<div class="px-2 pb-2 pt-1.5">
			<div
				v-if="locked"
				class="flex items-center gap-3 rounded-2xl bg-wa-panel px-3 py-2.5 text-sm text-wa-text shadow-[0_1px_0.5px_rgb(11_20_26/0.13)]"
			>
				<LucideClock class="size-4 shrink-0 text-wa-icon" />
				<span class="min-w-0 flex-1">The 24-hour window is closed. Send a template.</span>
				<button
					type="button"
					class="tap h-8 shrink-0 rounded-full bg-wa-green px-4 text-sm font-medium text-white"
					@click="templatesOpen = true"
				>
					Template
				</button>
			</div>
			<template v-else>
				<div
					v-if="file"
					class="mb-1.5 flex items-center gap-2 rounded-2xl bg-wa-panel px-3 py-2 text-sm text-wa-text"
				>
					<img
						v-if="file.preview"
						:src="file.preview"
						class="size-10 shrink-0 rounded-md object-cover"
						alt=""
					/>
					<LucideFileText v-else class="size-5 shrink-0 text-wa-icon" />
					<span class="min-w-0 flex-1 truncate">{{ file.file_name }}</span>
					<span v-if="uploading" class="text-wa-muted">Uploading…</span>
					<button
						type="button"
						class="tap grid size-7 place-items-center rounded-full text-wa-icon hover:bg-wa-chip"
						aria-label="Remove the file"
						@click="clearFile"
					>
						<LucideX class="size-4" />
					</button>
				</div>
				<ChatAttachMenu
					v-if="attachOpen"
					@file="pick"
					@pick="openSheet"
					@close="attachOpen = false"
				/>
				<form class="flex items-end gap-1.5" @submit.prevent="send">
					<!-- WhatsApp's input: emoji, the text, attach and camera in one white pill -->
					<div
						class="flex min-h-12 min-w-0 flex-1 items-end rounded-[1.5rem] bg-wa-panel px-1 shadow-[0_1px_0.5px_rgb(11_20_26/0.13)]"
					>
						<button
							type="button"
							class="tap grid size-11 shrink-0 place-items-center rounded-full text-wa-icon hover:bg-wa-chip"
							:aria-label="emojiOpen ? 'Show the keyboard' : 'Emoji'"
							:aria-expanded="emojiOpen"
							@click="toggleEmoji"
						>
							<LucideKeyboard v-if="emojiOpen" class="size-6" />
							<LucideSmile v-else class="size-6" />
						</button>
						<textarea
							ref="box"
							v-model="text"
							rows="1"
							maxlength="4096"
							placeholder="Message"
							aria-label="Message"
							class="max-h-36 min-h-12 min-w-0 flex-1 resize-none border-0 bg-transparent px-1 py-3 text-base text-wa-text placeholder:text-wa-muted focus:ring-0"
							@input="grow"
							@focus="emojiOpen = false"
							@keydown.enter.exact="onEnter"
						/>
						<button
							type="button"
							class="tap grid size-11 shrink-0 place-items-center rounded-full text-wa-icon hover:bg-wa-chip"
							aria-label="Attach"
							aria-haspopup="menu"
							:aria-expanded="attachOpen"
							@click="attachOpen = !attachOpen"
						>
							<LucidePaperclip class="size-5 -rotate-45" />
						</button>
						<!-- while typing WhatsApp hides the camera to give the text room -->
						<label
							v-if="!text"
							class="tap grid size-11 shrink-0 cursor-pointer place-items-center rounded-full text-wa-icon hover:bg-wa-chip"
							aria-label="Take a photo"
						>
							<LucideCamera class="size-5" />
							<input
								type="file"
								class="sr-only"
								accept="image/*"
								capture="environment"
								:disabled="uploading"
								@change="onCamera"
							/>
						</label>
					</div>
					<button
						type="submit"
						class="tap grid size-12 shrink-0 place-items-center rounded-full bg-wa-green text-white transition-opacity disabled:opacity-50"
						:disabled="!canSend"
						aria-label="Send"
					>
						<LucideSendHorizontal class="size-5" />
					</button>
				</form>
				<p v-if="error" class="px-2 pt-1.5 text-sm text-ink-red-6" role="alert">
					{{ error }}
				</p>
			</template>
		</div>
		<ChatEmojiPanel v-if="emojiOpen && !locked" @pick="addEmoji" />
		<ChatTemplateSheet
			v-model="templatesOpen"
			:chat="chat.name"
			@sent="emit('sent', $event)"
		/>
		<ChatLocationSheet v-model="locationOpen" :send="sendText" />
		<ChatContactSheet v-model="contactOpen" :send="sendText" />
	</footer>
</template>

<script setup>
// Write in a chat like in WhatsApp: text with emoji, a photo from the camera or gallery, a
// document, a location or a contact. A Meta WhatsApp chat whose 24-hour window has closed takes
// only an approved template.
import { computed, nextTick, onBeforeUnmount, ref } from "vue";
import ChatAttachMenu from "@/components/ChatAttachMenu.vue";
import ChatContactSheet from "@/components/ChatContactSheet.vue";
import ChatEmojiPanel from "@/components/ChatEmojiPanel.vue";
import ChatLocationSheet from "@/components/ChatLocationSheet.vue";
import ChatTemplateSheet from "@/components/ChatTemplateSheet.vue";
import { errorText, post } from "@/utils/api";
import { uploadPrivateFile } from "@/utils/upload";

const props = defineProps({ chat: { type: Object, required: true } });
const emit = defineEmits(["sent"]);

const text = ref("");
const file = ref(null);
const uploading = ref(false);
const sending = ref(false);
const error = ref("");
const templatesOpen = ref(false);
const attachOpen = ref(false);
const emojiOpen = ref(false);
const locationOpen = ref(false);
const contactOpen = ref(false);
const box = ref(null);

const locked = computed(() => props.chat.source === "Meta" && !props.chat.window?.open);
const canSend = computed(
	() => !sending.value && !uploading.value && (text.value.trim() || file.value)
);
// on a laptop Enter sends and Shift Enter breaks the line; a phone's Enter breaks the line
const sendsOnEnter = window.matchMedia("(hover: hover) and (pointer: fine)").matches;

function grow() {
	const el = box.value;
	if (!el) return;
	el.style.height = "auto";
	el.style.height = `${el.scrollHeight}px`;
}

function onEnter(event) {
	if (!sendsOnEnter) return;
	event.preventDefault();
	if (canSend.value) send();
}

// the emoji panel takes the keyboard's place, as in WhatsApp
function toggleEmoji() {
	emojiOpen.value = !emojiOpen.value;
	attachOpen.value = false;
	if (emojiOpen.value) box.value?.blur();
	else box.value?.focus();
}

// at the cursor, not at the end
async function addEmoji(emoji) {
	const el = box.value;
	const at = el ? el.selectionStart : text.value.length;
	const end = el ? el.selectionEnd : at;
	text.value = text.value.slice(0, at) + emoji + text.value.slice(end);
	await nextTick();
	if (el) el.selectionStart = el.selectionEnd = at + emoji.length;
	grow();
}

function openSheet(kind) {
	attachOpen.value = false;
	if (kind === "location") locationOpen.value = true;
	if (kind === "contact") contactOpen.value = true;
}

function onCamera(event) {
	const picked = event.target.files?.[0];
	event.target.value = "";
	if (picked) pick(picked);
}

async function pick(picked) {
	attachOpen.value = false;
	clearFile();
	error.value = "";
	uploading.value = true;
	const preview = picked.type.startsWith("image/") ? URL.createObjectURL(picked) : "";
	file.value = { file_name: picked.name, preview };
	try {
		const uploaded = await uploadPrivateFile(picked, picked.name);
		file.value = { ...uploaded, preview };
	} catch {
		clearFile();
		error.value = "The file couldn't be uploaded. Try again.";
	} finally {
		uploading.value = false;
	}
}

function clearFile() {
	if (file.value?.preview) URL.revokeObjectURL(file.value.preview);
	file.value = null;
}

async function send() {
	const sent = await deliver(text.value, file.value?.name);
	if (!sent) return;
	text.value = "";
	clearFile();
	await nextTick();
	grow();
}

// a location or contact goes as its own message, and leaves what is typed alone
function sendText(message) {
	return deliver(message);
}

async function deliver(message, fileName = undefined) {
	sending.value = true;
	error.value = "";
	try {
		const sent = await post("periskope_connector.api.compose.send", {
			chat: props.chat.name,
			text: message,
			file: fileName,
		});
		emit("sent", sent);
		return true;
	} catch (e) {
		error.value = errorText(e, "The message wasn't sent. Try again.");
		return false;
	} finally {
		sending.value = false;
	}
}

onBeforeUnmount(clearFile);
</script>
