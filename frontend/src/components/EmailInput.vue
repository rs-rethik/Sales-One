<template>
	<div class="flex flex-col gap-1.5">
		<input
			:id="id"
			v-model="value"
			type="email"
			inputmode="email"
			autocapitalize="off"
			autocomplete="off"
			spellcheck="false"
			class="field"
			:placeholder="placeholder"
			:aria-invalid="showProblem"
			:aria-describedby="showProblem ? `${id}-problem` : undefined"
			@blur="onBlur"
		/>
		<p
			v-if="showProblem"
			:id="`${id}-problem`"
			role="alert"
			class="flex items-start gap-1.5 text-sm text-ink-red-7"
		>
			<LucideCircleAlert class="mt-0.5 size-4 shrink-0" />
			<span class="min-w-0 flex-1">
				{{ problem }}
				<!-- a misspelt provider: one tap puts it right -->
				<button
					v-if="fix"
					type="button"
					class="font-semibold text-brand-ink underline"
					@click="value = fix"
				>
					Use {{ fix }}
				</button>
			</span>
		</p>
	</div>
</template>

<script setup>
// An email address, optional. Junk (test@test.com, na@na.com, a throwaway inbox, gmial.com) says
// why under the box once the rep moves on, and the form can't be saved with it (utils/email.js;
// the server checks again).
import { computed, ref, watch } from "vue";
import { emailFix, emailProblem } from "@/utils/email";

const value = defineModel({ type: String, default: "" });
defineProps({
	id: { type: String, default: undefined },
	placeholder: { type: String, default: "name@company.in" },
});

// told once the rep leaves the box, so a half-typed address isn't called wrong
const touched = ref(false);
const problem = computed(() => emailProblem(value.value));
const fix = computed(() => emailFix(value.value));
const showProblem = computed(() => touched.value && Boolean(problem.value));

function onBlur() {
	value.value = (value.value || "").trim();
	touched.value = true;
}

// filled from outside (a customer's contact, a card): checked at once
watch(value, (text, before) => {
	if (!text) touched.value = false;
	else if (!before && text.length > 3) touched.value = true;
});
</script>
