<template>
	<!-- nothing yet: snap or pick a photo; on a laptop, drop one here too -->
	<label
		v-if="state === 'empty'"
		class="flex cursor-pointer items-center rounded-field border border-dashed transition-[background-color,border-color,box-shadow]"
		:class="[
			compact ? 'gap-3 p-3' : 'h-32 flex-col justify-center gap-1 p-4 text-center',
			dragOver
				? 'border-[color:var(--brand)] bg-brand-soft shadow-[0_0_0_4px_var(--brand-soft)]'
				: 'border-outline-gray-3 hover:bg-surface-gray-1 active:bg-surface-gray-2',
		]"
		@dragenter.prevent="dragOver = true"
		@dragover.prevent="dragOver = true"
		@dragleave="dragOver = false"
		@drop.prevent="onDrop"
	>
		<component
			:is="dragOver ? LucideUpload : icon"
			class="shrink-0"
			:class="[
				compact ? 'size-6' : 'size-7',
				dragOver ? 'text-brand-ink' : 'text-ink-gray-5',
			]"
		/>
		<span class="flex min-w-0 flex-1 flex-col" :class="!compact && 'items-center'">
			<span
				class="text-sm font-medium"
				:class="dragOver ? 'text-brand-ink' : 'text-ink-gray-8'"
				>{{ dragOver ? "Release to add the photo" : prompt }}</span
			>
			<span v-if="notPhoto && !dragOver" class="text-xs text-danger"
				>That isn't a photo. Pick a photo instead.</span
			>
			<span v-else-if="hint && !dragOver" class="text-xs text-ink-gray-5">{{ hint }}</span>
		</span>
		<span
			v-if="compact && !dragOver"
			class="shrink-0 rounded-control bg-surface-gray-2 px-3 py-1.5 text-sm font-medium text-ink-gray-8"
			>{{ action }}</span
		>
		<input
			type="file"
			accept="image/*"
			capture="environment"
			class="sr-only"
			:aria-label="prompt"
			@change="onPick"
		/>
	</label>

	<!-- a photo: its upload as it goes, a retry that keeps it, then a preview to replace or remove -->
	<div
		v-else
		class="flex gap-3 rounded-field border p-3"
		:class="
			state === 'failed'
				? 'border-[color:var(--danger)] bg-danger-soft'
				: 'border-outline-gray-2'
		"
		aria-live="polite"
	>
		<img
			:src="preview"
			:alt="alt"
			class="shrink-0 rounded-control object-cover"
			:class="[compact ? 'h-14 w-20' : 'size-20', state === 'uploading' && 'opacity-60']"
		/>
		<div class="flex min-w-0 flex-1 flex-col gap-1.5">
			<div class="flex items-baseline gap-2">
				<span class="min-w-0 flex-1 truncate text-sm font-medium text-ink-gray-9">{{
					alt
				}}</span>
				<span
					v-if="state !== 'done'"
					class="shrink-0 text-sm font-semibold tabular-nums"
					:class="state === 'failed' ? 'text-danger' : 'text-brand-ink'"
					>{{ percent }}%</span
				>
			</div>
			<div
				v-if="state !== 'done'"
				class="h-1.5 overflow-hidden rounded-pill bg-surface-gray-3"
				role="progressbar"
				:aria-valuenow="percent"
				aria-valuemin="0"
				aria-valuemax="100"
			>
				<span
					class="block h-full rounded-pill transition-[width] duration-base"
					:class="state === 'failed' ? 'bg-[color:var(--danger)]' : 'bg-brand'"
					:style="{ width: `${percent}%` }"
				/>
			</div>
			<p v-if="state === 'uploading'" class="text-xs tabular-nums text-ink-gray-6">
				{{ size(sent) }} of {{ size(blob?.size || 0) }}
			</p>
			<p v-else-if="state === 'failed'" class="text-sm text-danger">
				{{ problem }} The photo is kept.
			</p>
			<p v-else class="flex items-center gap-1.5 text-sm text-success">
				<LucideCircleCheck class="size-4 shrink-0" />
				Added · JPG · {{ size(blob?.size || 0) }}
			</p>
			<div v-if="state !== 'uploading'" class="flex flex-wrap gap-2 pt-0.5">
				<button
					v-if="state === 'failed'"
					type="button"
					class="tap flex h-8 items-center gap-1.5 rounded-pill bg-brand px-3 text-sm font-semibold text-white"
					@click="send"
				>
					<LucideRotateCw class="size-3.5" /> Retry
				</button>
				<label
					v-else
					class="tap flex h-8 cursor-pointer items-center gap-1.5 rounded-pill bg-surface-gray-2 px-3 text-sm font-medium text-ink-gray-8 hover:bg-surface-gray-3"
				>
					<LucideRefreshCw class="size-3.5" /> {{ replaceLabel }}
					<input
						type="file"
						accept="image/*"
						capture="environment"
						class="sr-only"
						@change="onPick"
					/>
				</label>
				<button
					type="button"
					class="tap flex h-8 items-center gap-1.5 rounded-pill px-3 text-sm font-medium text-ink-gray-7 hover:bg-surface-gray-2"
					@click="remove"
				>
					<LucideTrash2 class="size-3.5" /> Remove
				</button>
			</div>
		</div>
	</div>
</template>

<script setup>
// A photo a rep adds to a form (a bill, a business card), uploaded as soon as it is picked:
// - the box answers back: on a laptop it lights up while a photo is dragged over it;
// - progress is real: percent and how much is sent, not a spinner;
// - a failed upload keeps the photo, and Retry sends it again (signal drops in the field);
// - once added it shows the photo itself, its size, and Replace and Remove.
// v-model is the uploaded file's URL ("" until it is added); busy is true while it uploads.
import { computed, onBeforeUnmount, ref } from "vue";
import LucideCamera from "~icons/lucide/camera";
import LucideUpload from "~icons/lucide/upload";
import { shrinkPhoto, uploadPrivate } from "@/utils/upload";

const url = defineModel({ type: String, default: "" });
const busy = defineModel("busy", { type: Boolean, default: false });
const props = defineProps({
	fileName: { type: String, required: true },
	prompt: { type: String, required: true },
	alt: { type: String, required: true },
	hint: { type: String, default: "" },
	// a single row (a business card next to the form) instead of a tall box
	compact: { type: Boolean, default: false },
	// the compact row's button, and the icon before the prompt
	action: { type: String, default: "Add photo" },
	icon: { type: [Object, Function], default: () => LucideCamera },
	replaceLabel: { type: String, default: "Replace" },
});
const emit = defineEmits(["uploaded", "removed"]);

const state = ref("empty"); // empty, uploading, failed, done
const blob = ref(null);
const preview = ref("");
const sent = ref(0);
const problem = ref("");
const dragOver = ref(false);
// a dropped file that isn't a photo (a PDF, a sheet): the box says so
const notPhoto = ref(false);

const percent = computed(() =>
	blob.value?.size ? Math.round((100 * sent.value) / blob.value.size) : 0
);
const size = (bytes) =>
	bytes >= 1048576
		? `${(bytes / 1048576).toFixed(1)} MB`
		: `${Math.max(1, Math.round(bytes / 1024))} KB`;

function onPick(event) {
	const file = event.target.files?.[0];
	// the same photo can be picked again after Remove
	event.target.value = "";
	if (file) take(file);
}

function onDrop(event) {
	dragOver.value = false;
	const file = event.dataTransfer.files?.[0];
	if (file) take(file);
}

async function take(file) {
	notPhoto.value = !file.type.startsWith("image/");
	if (notPhoto.value) return;
	if (preview.value) URL.revokeObjectURL(preview.value);
	preview.value = URL.createObjectURL(file);
	url.value = "";
	state.value = "uploading";
	busy.value = true;
	sent.value = 0;
	try {
		blob.value = await shrinkPhoto(file);
	} catch {
		// a format the phone can't redraw: send it as it is
		blob.value = file;
	}
	await send();
}

async function send() {
	state.value = "uploading";
	busy.value = true;
	problem.value = "";
	try {
		const fileUrl = await uploadPrivate(blob.value, props.fileName, (share) => {
			sent.value = Math.round(share * blob.value.size);
		});
		sent.value = blob.value.size;
		url.value = fileUrl;
		state.value = "done";
		emit("uploaded", fileUrl);
	} catch (e) {
		problem.value = e.message || "The upload stopped.";
		state.value = "failed";
	} finally {
		busy.value = false;
	}
}

function remove() {
	if (preview.value) URL.revokeObjectURL(preview.value);
	state.value = "empty";
	blob.value = null;
	preview.value = "";
	sent.value = 0;
	url.value = "";
	emit("removed");
}

onBeforeUnmount(() => preview.value && URL.revokeObjectURL(preview.value));
</script>
