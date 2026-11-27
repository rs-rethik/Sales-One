<template>
	<div class="flex min-h-0 flex-1 flex-col">
		<PageBody title="New lead" subtitle="Someone you will follow up" back="Back" width="sm">
			<FormField v-slot="{ id }" label="Mobile" :hint="mobileHint">
				<input
					:id="id"
					v-model="form.mobile_no"
					type="tel"
					inputmode="tel"
					autocomplete="off"
					class="field tabular-nums"
					placeholder="98430 12345"
				/>
			</FormField>
			<ExistingRecord
				v-if="found"
				:found="found"
				@deal="
					router.push({
						name: 'NewDeal',
						query: { organization: found.organization, mobile: form.mobile_no },
					})
				"
			/>
			<!-- the number is on one or more ERPNext customers: their details fill the form -->
			<section v-if="customers.length && !found" class="panel flex flex-col">
				<p class="px-4 pb-1 pt-3 text-sm font-medium text-ink-gray-6">
					{{
						customers.length === 1
							? "Found in customers"
							: `On ${customers.length} customers — pick one`
					}}
				</p>
				<button
					v-for="row in customers"
					:key="row.customer"
					type="button"
					class="flex items-center gap-3 border-t border-outline-gray-1 px-4 py-2.5 text-left first-of-type:border-t-0 hover:bg-surface-gray-1 active:bg-surface-gray-2"
					:aria-pressed="chosen === row.customer"
					@click="fill(row)"
				>
					<InitialsAvatar :name="row.organization" size="sm" />
					<span class="flex min-w-0 flex-1 flex-col">
						<span class="truncate text-base text-ink-gray-9">{{
							row.organization
						}}</span>
						<span class="truncate text-sm text-ink-gray-6">{{
							[row.first_name, row.city, row.email].filter(Boolean).join(" · ") ||
							"No other details saved"
						}}</span>
					</span>
					<LucideCheck
						v-if="chosen === row.customer"
						class="size-5 shrink-0 text-brand-ink"
					/>
				</button>
			</section>
			<FormField v-slot="{ id }" label="Name">
				<input
					:id="id"
					v-model="form.first_name"
					type="text"
					class="field"
					placeholder="Senthil Kumar"
				/>
			</FormField>
			<FormField
				v-slot="{ id }"
				label="Company"
				hint="Leave empty if you don't know it yet."
			>
				<input
					:id="id"
					v-model="form.organization"
					type="text"
					class="field"
					placeholder="Velan Fabrics"
				/>
			</FormField>
			<FormField v-slot="{ id }" label="City">
				<input
					:id="id"
					v-model="form.city"
					type="text"
					class="field"
					placeholder="Tiruppur"
				/>
			</FormField>
			<FormField v-slot="{ id }" label="Email">
				<input
					:id="id"
					v-model="form.email"
					type="email"
					inputmode="email"
					class="field"
					placeholder="name@company.in"
				/>
			</FormField>
			<FormField v-slot="{ id }" label="Source">
				<select :id="id" v-model="form.source" class="field">
					<option value="">Not known</option>
					<option v-for="source in formOptions.sources" :key="source" :value="source">
						{{ source }}
					</option>
				</select>
			</FormField>
			<CaptureProducts v-model="items" simple />
		</PageBody>
		<FormFooter
			label="Save lead"
			note="The lead is yours; it shows on your pipeline."
			:error="error"
			:loading="saving"
			:disabled="!ready || blocked"
			@submit="save"
		/>
	</div>
</template>

<script setup>
import { computed, reactive, ref, watch } from "vue";
import { useRouter } from "vue-router";
import CaptureProducts from "@/components/CaptureProducts.vue";
import ExistingRecord from "@/components/ExistingRecord.vue";
import FormField from "@/components/FormField.vue";
import FormFooter from "@/components/FormFooter.vue";
import InitialsAvatar from "@/components/InitialsAvatar.vue";
import PageBody from "@/components/PageBody.vue";
import { refreshCounts } from "@/ui";
import { errorText, get, post } from "@/utils/api";
import { formOptions, loadFormOptions } from "@/utils/options";

const FILLED = ["first_name", "organization", "city", "email", "source"];
const router = useRouter();
const form = reactive({
	mobile_no: "",
	first_name: "",
	organization: "",
	city: "",
	email: "",
	source: "",
});
const items = ref([]);
const found = ref(null);
const customers = ref([]);
const chosen = ref("");
const looking = ref(false);
const saving = ref(false);
const error = ref("");
// what the lookup put in each field, so a different number can take it out again
let filled = {};
let timer = null;
let latest = 0;

const digits = computed(() => form.mobile_no.replace(/\D/g, ""));
const ready = computed(() => digits.value.length >= 10 && form.first_name.trim());
// an open lead or deal (or a contact of a CRM organisation) has the number: saving makes nothing
const blocked = computed(() => Boolean(found.value));
const mobileHint = computed(() => {
	if (digits.value.length < 10) return "We look the number up in your customers as you type.";
	if (looking.value) return "Looking up the number…";
	if (!found.value && !customers.value.length)
		return "Not in the CRM or your customers: a new person.";
	return "";
});

watch(digits, (value) => {
	clearTimeout(timer);
	const ticket = ++latest;
	if (value.length < 10) {
		reset();
		return;
	}
	timer = setTimeout(async () => {
		looking.value = true;
		try {
			const result = await get("sales_one.api.create.lookup_mobile", {
				mobile: form.mobile_no,
			});
			if (ticket !== latest) return;
			reset();
			found.value = result.existing;
			customers.value = result.customers;
			if (result.customers.length === 1) fill(result.customers[0]);
		} catch {
			if (ticket === latest) reset();
		} finally {
			if (ticket === latest) looking.value = false;
		}
	}, 400);
});

// Put the customer's details in the fields the salesperson hasn't typed in.
function fill(row) {
	clearFilled();
	chosen.value = row.customer;
	const values = {
		first_name: row.first_name,
		organization: row.organization,
		city: row.city,
		email: row.email,
		source: formOptions.sources.includes("Existing Customer") ? "Existing Customer" : "",
	};
	for (const key of FILLED) {
		if (!form[key] && values[key]) {
			form[key] = values[key];
			filled[key] = values[key];
		}
	}
}

function clearFilled() {
	for (const [key, value] of Object.entries(filled)) if (form[key] === value) form[key] = "";
	filled = {};
}

function reset() {
	clearFilled();
	found.value = null;
	customers.value = [];
	chosen.value = "";
}

async function save() {
	saving.value = true;
	error.value = "";
	try {
		const result = await post("sales_one.api.create.create_lead", {
			values: {
				...form,
				items: items.value.map((line) => ({
					item_code: line.item_code,
					qty: line.qty || 0,
				})),
			},
		});
		if (result.existing) {
			found.value = result.existing;
			return;
		}
		refreshCounts();
		router.replace({ name: "Lead", params: { name: result.name } });
	} catch (e) {
		error.value = errorText(e, "The lead couldn't be saved. Try again.");
	} finally {
		saving.value = false;
	}
}

loadFormOptions().catch(() => {});
</script>
