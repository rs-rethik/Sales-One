<template>
	<div class="flex flex-col gap-1.5">
		<label :for="id" class="text-sm font-medium text-ink-gray-8">
			GSTIN <span class="font-normal text-ink-gray-5">· optional</span>
		</label>
		<div class="relative">
			<input
				:id="id"
				v-model="gstin"
				type="text"
				autocapitalize="characters"
				autocomplete="off"
				spellcheck="false"
				maxlength="20"
				class="field pr-10 uppercase tabular-nums"
				placeholder="33ABCDE1234F1Z5"
				:aria-invalid="invalid"
				:aria-describedby="status ? `${id}-status` : undefined"
			/>
			<span class="pointer-events-none absolute inset-y-0 right-3 grid place-items-center">
				<LucideLoaderCircle v-if="looking" class="size-4 animate-spin text-ink-gray-5" />
				<LucideCircleCheck v-else-if="found" class="size-4 text-success" />
			</span>
		</div>
		<p
			v-if="status"
			:id="`${id}-status`"
			class="flex items-start gap-1.5 text-sm"
			:class="tone"
			aria-live="polite"
		>
			<LucideCircleAlert v-if="problem || invalid" class="mt-0.5 size-4 shrink-0" />
			<span>{{ status }}</span>
		</p>
	</div>
</template>

<script setup>
// A lead's GSTIN, which is optional. Once it is a valid GSTIN, the server returns the name the lead's
// company takes: an existing customer's, else the GST portal's legal name (sales_one/gstin.py).
// Only the name is used here; the customer and its address are made when the lead becomes a deal.
import { computed, ref, useId, watch } from "vue";
import { errorText, post } from "@/utils/api";

// the GSTIN's shape, as Pranera CRM checks it: the server checks it again
const GSTIN_FORMAT = /^[0-9]{2}[A-Z]{5}[0-9]{4}[A-Z][1-9A-Z]Z[0-9A-Z]$/;

const gstin = defineModel({ type: String, default: "" });
// found: what the GSTIN gives the lead, { organization, state, city, contact, customer } (the page
// fills them and locks its Company field), or null once the GSTIN changes or is cleared (the field
// opens again, keeping what was filled)
const emit = defineEmits(["found"]);
const id = useId();

const looking = ref(false);
const found = ref(null);
const problem = ref("");
let latest = 0;

const clean = computed(() => (gstin.value || "").replace(/\s/g, "").toUpperCase());
const invalid = computed(() => clean.value.length >= 15 && !GSTIN_FORMAT.test(clean.value));

watch(clean, async (value) => {
	const ticket = ++latest;
	if (found.value) emit("found", null);
	found.value = null;
	problem.value = "";
	if (!GSTIN_FORMAT.test(value)) return;
	looking.value = true;
	try {
		const result = await post("sales_one.api.create.organization_for_gstin", {
			gstin: value,
		});
		if (ticket !== latest) return;
		found.value = result;
		emit("found", result);
	} catch (e) {
		if (ticket === latest)
			problem.value = errorText(
				e,
				"The GSTIN couldn't be looked up. Type the company name; the GSTIN is still saved."
			);
	} finally {
		if (ticket === latest) looking.value = false;
	}
});

const status = computed(() => {
	if (invalid.value)
		return "This isn't a valid GSTIN: 15 letters and digits, like 33ABCDE1234F1Z5.";
	if (looking.value) return "Looking up the GSTIN…";
	if (problem.value) return problem.value;
	if (found.value?.customer) return "Already a customer.";
	// the company field shows the name; only a GSTIN that isn't active is worth a word
	if (found.value?.status && found.value.status.toLowerCase() !== "active")
		return `The GST portal says this GSTIN is ${found.value.status}.`;
	return "";
});

const tone = computed(() => {
	if (invalid.value || problem.value) return "text-ink-red-7";
	if (found.value?.status && found.value.status.toLowerCase() !== "active")
		return "text-ink-amber-8";
	if (found.value) return "text-ink-gray-7";
	return "text-ink-gray-5";
});
</script>
