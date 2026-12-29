<template>
	<button
		ref="field"
		v-bind="$attrs"
		:id="id"
		type="button"
		class="field flex items-center gap-2 text-left"
		aria-haspopup="listbox"
		:aria-expanded="open"
		:aria-label="label ? `${label}: ${chosen?.label || placeholder}` : undefined"
		@click="open = !open"
	>
		<span
			class="min-w-0 flex-1 truncate"
			:class="chosen ? 'text-ink-gray-9' : 'text-ink-gray-5'"
		>
			{{ chosen ? chosen.short || chosen.label : placeholder }}
		</span>
		<LucideChevronDown class="size-4 shrink-0 text-ink-gray-5" aria-hidden="true" />
	</button>

	<SelectMenu v-if="open && isDesktop" :anchor="field" @close="open = false">
		<SelectOptions
			compact
			:list="list"
			:value="model"
			:label="label || placeholder"
			:allow-custom="allowCustom"
			@pick="pick"
		/>
	</SelectMenu>
	<BottomSheet v-else-if="!isDesktop" v-model="open" :title="label || placeholder">
		<SelectOptions
			:list="list"
			:value="model"
			:label="label || placeholder"
			:allow-custom="allowCustom"
			@pick="pick"
		/>
	</BottomSheet>
</template>

<script setup>
// A dropdown in the app's own look. The box is a field; it opens a menu under it on a laptop, or a
// sheet on a phone or tablet, with the choices as rows, so a long choice wraps instead of running off
// the screen as the browser's own select list did. A list longer than 8 can be searched.
// options: strings, or { value, label, short } (short: what the box shows, e.g. "+91").
// allowCustom: the search can also take a name the list doesn't have (a city).
import { computed, ref } from "vue";
import BottomSheet from "@/components/BottomSheet.vue";
import SelectMenu from "@/components/SelectMenu.vue";
import SelectOptions from "@/components/SelectOptions.vue";
import { isDesktop } from "@/desktop";

// two roots (the box and its sheet): a class given to it goes on the box
defineOptions({ inheritAttrs: false });

const model = defineModel({ type: String, default: "" });
const props = defineProps({
	options: { type: Array, required: true },
	id: { type: String, default: undefined },
	// the sheet's title, e.g. "Source"
	label: { type: String, default: "" },
	placeholder: { type: String, default: "Pick one" },
	// "" is a choice of its own (e.g. "Not known"): listed first with the placeholder as its name
	allowEmpty: { type: Boolean, default: false },
	// a name typed in the search can be used even when the list doesn't have it
	allowCustom: { type: Boolean, default: false },
});

const open = ref(false);
const field = ref(null);

const list = computed(() => {
	const rows = props.options.map((o) =>
		typeof o === "string" ? { value: o, label: o } : { ...o, label: o.label ?? o.value }
	);
	return props.allowEmpty ? [{ value: "", label: props.placeholder }, ...rows] : rows;
});
const chosen = computed(() => {
	if (model.value === "" && !props.allowEmpty) return null;
	const found = list.value.find((o) => o.value === model.value);
	return (
		found ||
		(props.allowCustom && model.value ? { value: model.value, label: model.value } : null)
	);
});
function pick(value) {
	model.value = value;
	open.value = false;
	if (isDesktop.value) field.value?.focus();
}
</script>
