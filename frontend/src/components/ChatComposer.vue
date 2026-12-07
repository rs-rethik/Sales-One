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
				<ReplySuggestions kind="chat" :name="chat.name" @pick="useSuggestion" />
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
				<p
					v-if="canUndo"
					class="mb-1.5 ml-1 flex w-fit items-center gap-2 rounded-full bg-wa-panel px-3 py-1 text-[13px] text-wa-muted shadow-[0_1px_0.5px_rgb(11_20_26/0.13)]"
					role="status"
				>
					Spelling and grammar fixed
					<button type="button" class="font-semibold text-wa-green" @click="undo">
						Undo
					</button>
				</p>
				<!-- the message being answered or edited, above the box as in WhatsApp -->
				<div
					v-if="editing || replyTo"
					class="mb-1.5 flex items-center gap-2 rounded-2xl border-l-4 border-wa-green bg-wa-panel py-1.5 pl-3 pr-1 text-[13px] shadow-[0_1px_0.5px_rgb(11_20_26/0.13)]"
				>
					<span class="flex min-w-0 flex-1 flex-col">
						<span class="truncate font-medium text-wa-green-deep">{{
							stripTitle
						}}</span>
						<span class="truncate text-wa-muted">{{ stripText }}</span>
					</span>
					<button
						type="button"
						class="tap grid size-8 shrink-0 place-items-center rounded-full text-wa-icon hover:bg-wa-chip"
						:aria-label="editing ? 'Stop editing' : 'Stop replying to this message'"
						@click="emit('clear')"
					>
						<LucideX class="size-4" />
					</button>
				</div>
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
						<!-- with text typed, the camera's place holds Fix: spelling and grammar by AI -->
						<button
							v-else-if="boot.has_ai"
							type="button"
							class="tap grid size-11 shrink-0 place-items-center rounded-full text-wa-green hover:bg-wa-chip disabled:opacity-60"
							:aria-label="
								fixing ? 'Fixing spelling and grammar' : 'Fix spelling and grammar'
							"
							:title="fixing ? 'Fixing…' : 'Fix spelling and grammar'"
							:disabled="fixing || sending"
							@click="fix"
						>
							<LucideLoaderCircle v-if="fixing" class="size-5 animate-spin" />
							<LucideSpellCheck v-else class="size-5" />
						</button>
					</div>
					<button
						type="submit"
						class="tap grid size-12 shrink-0 place-items-center rounded-full bg-wa-green text-white transition-opacity disabled:opacity-50"
						:disabled="!canSend"
						:aria-label="editing ? 'Save the edit' : 'Send'"
					>
						<LucideCheck v-if="editing" class="size-6" />
						<LucideSendHorizontal v-else class="size-5" />
					</button>
				</form>
				<p
					v-if="error || fixError"
					class="px-2 pt-1.5 text-sm text-ink-red-6"
					role="alert"
				>
					{{ error || fixError }}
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
import { computed, nextTick, onBeforeUnmount, ref, watch } from "vue";
import ChatAttachMenu from "@/components/ChatAttachMenu.vue";
import ChatContactSheet from "@/components/ChatContactSheet.vue";
import ChatEmojiPanel from "@/components/ChatEmojiPanel.vue";
import ChatLocationSheet from "@/components/ChatLocationSheet.vue";
import ChatTemplateSheet from "@/components/ChatTemplateSheet.vue";
import ReplySuggestions from "@/components/ReplySuggestions.vue";
import { boot } from "@/boot";
import { errorText, post } from "@/utils/api";
import { useBackClose } from "@/utils/back";
import { useFix } from "@/utils/fix";
import { uploadPrivateFile } from "@/utils/upload";

const props = defineProps({
	chat: { type: Object, required: true },
	// a message picked to answer: the reply quotes it
	replyTo: { type: Object, default: null },
	// our own message picked to edit: the box holds its text, and Send saves the change
	editing: { type: Object, default: null },
});
// sent(message), edited(message), clear: the user stopped replying or editing
const emit = defineEmits(["sent", "edited", "clear"]);

const KINDS = { image: "Photo", video: "Video", audio: "Voice message", document: "Document" };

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
const { fix, undo, fixing, error: fixError, canUndo } = useFix(text, "whatsapp");
// the phone's Back closes the emoji keyboard and the attach menu before it leaves the chat
useBackClose(emojiOpen, () => (emojiOpen.value = false));
useBackClose(attachOpen, () => (attachOpen.value = false));

const locked = computed(() => props.chat.source === "Meta" && !props.chat.window?.open);
const canSend = computed(() => {
	if (sending.value || uploading.value) return false;
	if (props.editing) return !!text.value.trim() && text.value.trim() !== props.editing.body;
	return !!(text.value.trim() || file.value);
});
const stripTitle = computed(() => {
	if (props.editing) return "Edit message";
	return props.replyTo.direction === "Outgoing" ? "You" : props.chat.title;
});
const stripText = computed(() => {
	const message = props.editing || props.replyTo;
	return message.body || KINDS[message.message_type] || "Message";
});

// picking a message to edit puts its text in the box; stopping takes it out again
watch(
	() => props.editing,
	(message, before) => {
		if (message) text.value = message.body || "";
		else if (before) text.value = "";
	}
);
watch(
	() => props.editing || props.replyTo,
	(message) => message && nextTick(() => box.value?.focus())
);
// on a laptop Enter sends and Shift Enter breaks the line; a phone's Enter breaks the line
const sendsOnEnter = window.matchMedia("(hover: hover) and (pointer: fine)").matches;

function grow() {
	const el = box.value;
	if (!el) return;
	el.style.height = "auto";
	el.style.height = `${el.scrollHeight}px`;
}
// the box fits its text however it changes: typing, an emoji, a suggestion, Fix or Undo, sending
watch(text, () => nextTick(grow));

// a picked AI suggestion goes into the box to edit, not straight to the customer
function useSuggestion(reply) {
	text.value = reply;
	box.value?.focus();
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
	if (props.editing) return saveEdit();
	const sent = await deliver(text.value, file.value?.name);
	if (!sent) return;
	text.value = "";
	clearFile();
}

// a location or contact goes as its own message, and leaves what is typed alone
function sendText(message) {
	return deliver(message);
}

async function saveEdit() {
	sending.value = true;
	error.value = "";
	try {
		const row = await post("periskope_connector.api.message_actions.edit", {
			message: props.editing.name,
			text: text.value,
		});
		emit("edited", row);
	} catch (e) {
		error.value = errorText(e, "The message wasn't changed. Try again.");
	} finally {
		sending.value = false;
	}
}

async function deliver(message, fileName = undefined) {
	const answered = props.replyTo;
	sending.value = true;
	error.value = "";
	try {
		const sent = await post("periskope_connector.api.compose.send", {
			chat: props.chat.name,
			text: message,
			file: fileName,
			reply_to: answered?.name,
		});
		// the server's row has no quoted text: show the answered message at once
		if (answered) sent.quoted = answered;
		emit("sent", sent);
		if (answered) emit("clear");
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
