<template>
	<div class="flex min-h-0 flex-1 flex-col">
		<PageBody
			title="Note"
			:subtitle="record ? `For ${record.title}` : 'Type it, say it or record it'"
			back="Back"
			width="sm"
		>
			<FormField v-slot="{ id }" label="Note">
				<textarea
					:id="id"
					v-model="text"
					rows="5"
					maxlength="5000"
					class="field"
					placeholder="What was said, what they need, what to do next"
					:readonly="listening"
				/>
				<button
					v-if="canListen"
					type="button"
					class="tap flex items-center gap-2 self-start rounded-control px-3 py-1.5 text-sm font-medium disabled:opacity-50"
					:class="
						listening
							? 'bg-surface-red-2 text-ink-red-7'
							: 'bg-brand-soft text-brand-ink active:opacity-80'
					"
					:disabled="recording || starting"
					:aria-pressed="listening"
					@click="toggleDictation"
				>
					<LucideSquare v-if="listening" class="size-4" />
					<LucideMic v-else class="size-4" />
					{{ listening ? "Stop dictating" : "Dictate" }}
				</button>
				<p v-if="listening" role="status" class="text-sm text-ink-gray-6">
					Listening. Speak, and your words show above.
				</p>
				<p v-else-if="dictationError" role="alert" class="text-sm text-ink-red-7">
					{{ dictationError }}
				</p>
			</FormField>

			<FormField label="Voice recording">
				<p v-if="!canRecord" class="text-sm text-ink-gray-6">
					This browser can't record. Type the note instead.
				</p>
				<div
					v-else-if="recording"
					class="flex items-center gap-3 rounded-field bg-surface-red-2 px-3 py-2.5"
				>
					<span class="relative grid size-8 place-items-center text-ink-red-6">
						<span
							class="voice-ring absolute inset-0 rounded-full"
							aria-hidden="true"
						/>
						<LucideMic class="relative size-4" />
					</span>
					<span
						class="min-w-0 flex-1 text-base tabular-nums text-ink-gray-9"
						role="timer"
					>
						{{ clock(seconds) }}
						<span class="text-sm text-ink-gray-6">
							{{ left <= 30 ? `stops in ${left} s` : `of ${clock(MAX_SECONDS)}` }}
						</span>
					</span>
					<Button variant="solid" @click="stop">
						<template #prefix><LucideSquare class="size-4" /></template>
						Stop
					</Button>
				</div>
				<div v-else-if="voice" class="flex flex-col gap-2">
					<VoicePlayer :src="voice.url" :seconds="voice.seconds" />
					<div class="flex gap-2">
						<Button :disabled="listening" @click="start">Record again</Button>
						<Button @click="drop">Remove</Button>
					</div>
				</div>
				<Button
					v-else
					size="lg"
					class="self-start"
					:loading="starting"
					:disabled="listening"
					@click="start"
				>
					<template #prefix><LucideMic class="size-4" /></template>
					Record
				</Button>
				<p v-if="recordError" role="alert" class="text-sm text-ink-red-7">
					{{ recordError }}
				</p>
				<p v-else-if="canRecord && !voice" class="text-sm text-ink-gray-5">
					Up to 5 minutes. Keep the screen on while you record.
				</p>
			</FormField>

			<FormField v-slot="{ id }" label="For (you can add it later)">
				<RecordPicker :id="id" v-model="record" customers />
			</FormField>
		</PageBody>
		<FormFooter
			label="Save note"
			:note="footNote"
			:error="error"
			:loading="saving"
			:disabled="!ready"
			@submit="save"
		/>
	</div>
</template>

<script setup>
import { Button } from "frappe-ui";
import { computed, onBeforeUnmount, onMounted, ref } from "vue";
import { onBeforeRouteLeave, useRoute, useRouter } from "vue-router";
import FormField from "@/components/FormField.vue";
import FormFooter from "@/components/FormFooter.vue";
import PageBody from "@/components/PageBody.vue";
import RecordPicker from "@/components/RecordPicker.vue";
import VoicePlayer from "@/components/VoicePlayer.vue";
import { errorText } from "@/utils/api";
import { contextFrom } from "@/utils/context";
import { dropKept } from "@/utils/kept";
import { recordRoute, saveNote } from "@/utils/notes";
import { MAX_SECONDS, canRecord, clock, useRecorder } from "@/utils/recorder";
import { toast } from "@/utils/toast";
import { canListen, useDictation } from "@/utils/voice";

const route = useRoute();
const router = useRouter();
const record = ref(contextFrom(route));
const text = ref("");
const saving = ref(false);
const error = ref("");
let saved = false;

const {
	recording,
	starting,
	seconds,
	left,
	voice,
	error: recordError,
	start,
	stop,
	drop,
} = useRecorder();

// dictated words go after what is already typed
let typed = "";
const {
	listening,
	error: dictationError,
	start: dictate,
	stop: stopDictating,
} = useDictation((words) => (text.value = [typed, words].filter(Boolean).join(" ")));

function toggleDictation() {
	if (listening.value) return stopDictating();
	typed = text.value.trim();
	dictate();
}

const busy = computed(() => recording.value || starting.value || listening.value);
const ready = computed(() => !busy.value && Boolean(text.value.trim() || voice.value));
const footNote = computed(() => {
	if (recording.value) return "Stop the recording to save the note.";
	if (listening.value) return "Stop dictating to save the note.";
	return record.value ? "" : "It stays in My notes until you link it.";
});

async function save() {
	saving.value = true;
	error.value = "";
	try {
		await saveNote({ text: text.value.trim(), record: record.value, voice: voice.value });
		saved = true;
		dropKept("notes:");
		if (record.value) dropKept(`${record.value.doctype}:${record.value.name}`);
		if (record.value?.doctype === "Customer") dropKept(`customer:${record.value.name}`);
		toast.success("Note saved");
		// back to the record it was opened from, not a second page of it
		if (
			route.query.name &&
			record.value?.name === route.query.name &&
			window.history.state?.back
		)
			router.back();
		else router.replace(record.value ? recordRoute(record.value) : { name: "Notes" });
	} catch (e) {
		error.value = errorText(
			e,
			"The note couldn't be saved. Check your connection and try again."
		);
	} finally {
		saving.value = false;
	}
}

// a recording can't be got back: ask before it is lost
const unsaved = () => !saved && Boolean(text.value.trim() || voice.value || recording.value);
onBeforeRouteLeave(
	() => !unsaved() || window.confirm("Leave without saving? The note will be lost.")
);
function onUnload(event) {
	if (unsaved()) event.preventDefault();
}

onMounted(() => {
	window.addEventListener("beforeunload", onUnload);
	// Home's Record button
	if (route.query.record) start();
});
onBeforeUnmount(() => window.removeEventListener("beforeunload", onUnload));
</script>
