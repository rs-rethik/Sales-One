<template>
	<FormField v-slot="{ id }" :label="question.label + (question.is_mandatory ? ' *' : '')">
		<!-- a few answers: tap one; a long list (industries): a select -->
		<select
			v-if="(question.options || []).length > MAX_PILLS"
			:id="id"
			:value="current ?? ''"
			class="field"
			@change="choose($event.target.value)"
		>
			<option value="">Pick one</option>
			<option v-for="option in question.options" :key="option.value" :value="option.value">
				{{ option.label }}
			</option>
		</select>
		<div v-else :id="id" class="flex flex-wrap gap-2" role="radiogroup">
			<button
				v-for="option in question.options"
				:key="option.value"
				type="button"
				role="radio"
				:aria-checked="current === option.value"
				:disabled="locked"
				class="rounded-full border px-3.5 py-1.5 text-sm font-medium transition-colors disabled:cursor-not-allowed"
				:class="
					current === option.value
						? 'border-transparent bg-brand-soft text-brand-ink'
						: 'border-outline-gray-2 bg-surface-base text-ink-gray-7 hover:bg-surface-gray-2 active:bg-surface-gray-3 disabled:opacity-50'
				"
				@click="choose(option.value)"
			>
				{{ option.label }}
			</button>
		</div>
	</FormField>
</template>

<script setup>
import { computed } from "vue";
import FormField from "@/components/FormField.vue";
import { defaultAnswer } from "@/utils/wizard";

// One customer question from Pranera CRM's Customer Wizard Mapping. v-model: the answers object.
const answers = defineModel({ type: Object, required: true });
const props = defineProps({
	question: { type: Object, required: true },
	locked: { type: Boolean, default: false },
});
const MAX_PILLS = 8;
const current = computed(
	() => answers.value[props.question.question_key] ?? defaultAnswer(props.question)
);

function choose(value) {
	if (props.locked) return;
	if (value) answers.value[props.question.question_key] = value;
	else delete answers.value[props.question.question_key];
}
</script>
