<template>
	<div class="flex flex-col gap-1.5">
		<div class="flex gap-2">
			<!-- the box shows only the code; the list has the countries' names -->
			<!-- the width is on a wrapper: a field always fills what holds it -->
			<div class="w-[5.75rem] shrink-0">
				<SelectField
					v-model="code"
					:options="CODE_OPTIONS"
					label="Country code"
					class="tabular-nums"
				/>
			</div>
			<input
				:id="id"
				:value="number"
				type="tel"
				inputmode="numeric"
				autocomplete="off"
				class="field min-w-0 flex-1 tabular-nums"
				:placeholder="code === DEFAULT_CODE ? '9843012345' : 'Mobile number'"
				:aria-invalid="showProblem"
				:aria-describedby="showProblem ? `${id}-problem` : undefined"
				@input="onInput"
				@blur="touched = true"
			/>
		</div>
		<p
			v-if="showProblem"
			:id="`${id}-problem`"
			role="alert"
			class="flex items-start gap-1.5 text-sm text-ink-red-7"
		>
			<LucideCircleAlert class="mt-0.5 size-4 shrink-0" />
			{{ problem }}
		</p>
	</div>
</template>

<script setup>
// A mobile number with its country code (India by default). v-model is the saved text,
// "+91 9843012345". Only digits go in, no more than the country's number has; a number pasted
// with its own "+code" sets the picker. A wrong number says why under the box.
import { computed, ref, watch } from "vue";
import SelectField from "@/components/SelectField.vue";
import {
	COUNTRY_CODES,
	DEFAULT_CODE,
	cleanNumber,
	countryOf,
	joinMobile,
	mobileProblem,
	splitMobile,
} from "@/utils/phone";

const value = defineModel({ type: String, default: "" });
defineProps({ id: { type: String, default: undefined } });

const CODE_OPTIONS = COUNTRY_CODES.map((row) => ({
	value: row.code,
	label: `${row.code}  ${row.country}`,
	short: row.code,
}));

const code = ref(DEFAULT_CODE);
const number = ref("");
// the length is told once the rep leaves the box or the number is as long as it gets
const touched = ref(false);

const problem = computed(() => mobileProblem(value.value));
const showProblem = computed(() => {
	if (!problem.value) return false;
	const [, most] = countryOf(code.value).digits;
	// a wrong first digit shows at once; a short number only once the rep moves on
	return touched.value || number.value.length >= most || /starts with/.test(problem.value);
});

// from outside (a card read, a link, a reset): show it split
watch(
	value,
	(text) => {
		if (text === joinMobile(code.value, number.value)) return;
		const parts = splitMobile(text);
		if (text) code.value = parts.code;
		number.value = cleanNumber(parts.code, parts.number);
		if (!text) touched.value = false;
	},
	{ immediate: true }
);

function onInput(event) {
	const typed = event.target.value;
	// a pasted "+971 50 123 4567": the code goes to the picker
	if (typed.trim().startsWith("+")) code.value = splitMobile(typed).code;
	const parts = typed.trim().startsWith("+") ? splitMobile(typed).number : typed;
	number.value = cleanNumber(code.value, parts);
	// letters and signs never show, even for a moment
	event.target.value = number.value;
	value.value = joinMobile(code.value, number.value);
}

// another country: the number is cut to its length and saved with the new code
watch(code, () => {
	number.value = cleanNumber(code.value, number.value);
	value.value = joinMobile(code.value, number.value);
});
</script>
