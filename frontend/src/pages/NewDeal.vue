<template>
	<div class="flex min-h-0 flex-1 flex-col">
		<PageBody
			title="New deal"
			subtitle="Customer knows the fabric, colour and quantity"
			back="Back"
			:width="isRoomy ? 'lg' : 'sm'"
		>
			<ExistingRecord
				v-if="found"
				:found="found"
				@deal="searchCustomer(found.organization)"
			/>

			<!-- on a tablet or laptop each part is a card (desk-card), with its label inside -->
			<div class="flex flex-col gap-4 md:grid md:grid-cols-2 md:gap-3">
				<div class="desk-card">
					<!-- 1. customer: an ERPNext customer, or a new name set up after saving -->
					<SectionLabel label="Customer *" />
					<button
						v-if="!customer"
						type="button"
						class="panel flex w-full items-center gap-3 border-dashed px-4 py-4 text-left text-base font-medium text-brand-ink hover:bg-surface-gray-1 active:bg-surface-gray-2"
						@click="openCustomers()"
					>
						<LucideSearch class="size-4" /> Choose the customer
					</button>
					<section v-else class="panel flex items-center gap-3 px-4 py-3">
						<InitialsAvatar :name="customer.customer_name" />
						<span class="flex min-w-0 flex-1 flex-col">
							<span class="truncate text-base font-semibold text-ink-gray-9">{{
								customer.customer_name
							}}</span>
							<span class="truncate text-sm text-ink-gray-6">{{
								customerLine
							}}</span>
						</span>
						<button
							type="button"
							class="rounded-control px-2 py-1 text-sm font-semibold text-brand-ink hover:bg-surface-gray-2 active:bg-surface-gray-3"
							@click="openCustomers()"
						>
							Change
						</button>
					</section>
					<p
						v-if="details?.long_overdue > 0"
						class="flex items-start gap-2 rounded-card bg-surface-amber-2 px-4 py-3 text-sm text-ink-amber-8"
					>
						<LucideTriangleAlert class="mt-0.5 size-4 shrink-0" />
						{{ rupees(details.long_overdue) }} overdue for more than 60 days. Accounts
						may hold dispatch.
					</p>
				</div>

				<!-- 2. contact: the one last used for this customer, or a new person -->
				<div v-if="customer || isRoomy" class="desk-card">
					<SectionLabel label="Contact *" />
					<p v-if="!customer" class="text-sm text-ink-gray-6">
						Choose the customer first
					</p>
					<div
						v-else-if="loadingCustomer"
						class="h-16 animate-pulse rounded-card bg-surface-gray-2"
					/>
					<template v-else>
						<section v-if="contact" class="panel flex items-center gap-3 px-4 py-3">
							<InitialsAvatar :name="contact.full_name || contact.name" />
							<span class="flex min-w-0 flex-1 flex-col">
								<span class="truncate text-base text-ink-gray-9">
									<strong class="font-semibold">{{
										contact.full_name || contact.name
									}}</strong>
									<template v-if="contact.designation">
										· {{ contact.designation }}</template
									>
								</span>
								<span class="truncate text-sm tabular-nums text-ink-gray-6">{{
									[
										contact.mobile_no,
										contact.last_deal &&
											`last deal ${shortDate(contact.last_deal)}`,
										contact.isNew && "new contact",
									]
										.filter(Boolean)
										.join(" · ")
								}}</span>
							</span>
							<button
								type="button"
								class="rounded-control px-2 py-1 text-sm font-semibold text-brand-ink hover:bg-surface-gray-2 active:bg-surface-gray-3"
								@click="contactSheet = true"
							>
								Change
							</button>
						</section>
						<button
							v-else
							type="button"
							class="panel flex w-full items-center gap-3 border-dashed px-4 py-4 text-left text-base font-medium text-brand-ink hover:bg-surface-gray-1 active:bg-surface-gray-2"
							@click="contactSheet = true"
						>
							<LucideUserPlus class="size-4" />
							{{ contacts.length ? "Choose the contact" : "Add the contact" }}
						</button>
						<p v-if="contact && contactAuto" class="px-1 text-sm text-ink-gray-6">
							Filled in automatically: the contact last used for this customer
						</p>
					</template>
				</div>
			</div>

			<!-- 3. fabrics: one line per colour, each with its quantity and the typed rate -->
			<section v-if="isRoomy" class="panel overflow-hidden">
				<div class="flex items-center justify-between gap-3 px-4 py-2.5">
					<SectionLabel label="Fabrics *" />
					<button
						type="button"
						class="flex h-8 items-center gap-1 rounded-full border border-outline-gray-2 px-3 text-sm font-semibold text-brand-ink hover:bg-surface-gray-1"
						@click="fabricSheet = true"
					>
						<LucidePlus class="size-3.5" /> Add fabric
					</button>
				</div>
				<div v-if="lines.length" class="overflow-x-auto">
					<DealFabricTable
						:lines="lines"
						:total-qty="totalQty"
						:value="dealValue"
						@update="(index, line) => (lines[index] = line)"
						@remove="lines.splice($event, 1)"
					/>
				</div>
				<p
					v-else
					class="border-t border-outline-gray-1 px-4 py-6 text-center text-sm text-ink-gray-6"
				>
					No fabric yet. Add the first one.
				</p>
			</section>
			<template v-else>
				<SectionLabel label="Fabrics *" />
				<DealFabricCard
					v-for="(line, index) in lines"
					:key="line.item_code"
					:line="line"
					@update="lines[index] = $event"
					@remove="lines.splice(index, 1)"
				/>
				<button
					type="button"
					class="flex w-full items-center justify-center gap-2 rounded-card border border-dashed border-outline-gray-3 px-4 py-4 text-base font-semibold text-brand-ink hover:bg-surface-gray-1 active:bg-surface-gray-2"
					@click="fabricSheet = true"
				>
					<LucidePlus class="size-4" /> Add fabric
				</button>
				<div v-if="lines.length" class="flex flex-col gap-0.5 px-1">
					<div class="flex items-baseline justify-between gap-3">
						<span class="text-base font-semibold text-ink-gray-9">Deal value</span>
						<span class="text-2xl font-bold tabular-nums text-ink-gray-9">{{
							rupees(dealValue)
						}}</span>
					</div>
					<p class="text-sm text-ink-gray-6">
						{{ totalLine }} · worked out from qty × rate
					</p>
				</div>
			</template>

			<!-- 4. source and the next action, which becomes a task -->
			<div class="flex flex-col gap-4 md:grid md:grid-cols-2 md:gap-3 lg:grid-cols-3">
				<div class="desk-card">
					<SectionLabel label="Source *" />
					<ChoicePills v-model="form.source" :options="sourceChips" />
					<button
						v-if="moreSources"
						type="button"
						class="self-start px-1 text-sm font-semibold text-brand-ink"
						@click="allSources = true"
					>
						More sources…
					</button>
					<!-- only where the site makes it mandatory on a deal -->
					<FormField
						v-if="options.needs_closing_date"
						v-slot="{ id }"
						label="Expected closing date *"
					>
						<DateField
							:id="id"
							v-model="form.expected_closure_date"
							:min="today"
							label="Expected closing date"
						/>
					</FormField>
				</div>

				<div class="desk-card">
					<SectionLabel label="Next action *" />
					<div class="grid grid-cols-2 gap-2 md:flex md:flex-wrap" role="radiogroup">
						<button
							v-for="{ label: action } in options.next_actions"
							:key="action"
							type="button"
							role="radio"
							:aria-checked="form.next_action === action"
							class="tap min-h-12 rounded-card border px-3 py-2 text-sm font-medium md:min-h-9 md:rounded-full md:px-3.5 md:py-1.5 lg:min-h-8 lg:px-3 lg:py-1"
							:class="
								form.next_action === action
									? 'border-brand bg-surface-green-1 text-ink-green-8'
									: 'border-outline-gray-2 bg-surface-base text-ink-gray-7 hover:bg-surface-gray-2'
							"
							@click="pickAction(action)"
						>
							{{ action }}
						</button>
					</div>
					<template v-if="form.next_action">
						<FormField label="Due *">
							<div class="flex flex-wrap gap-2" role="radiogroup">
								<button
									v-for="choice in dueChoices()"
									:key="choice.label"
									type="button"
									role="radio"
									:aria-checked="!pickingDate && form.due_date === choice.date"
									class="tap min-h-9 rounded-full border px-3.5 py-1.5 text-sm font-medium"
									:class="
										!pickingDate && form.due_date === choice.date
											? 'border-transparent bg-brand-soft text-brand-ink'
											: 'border-outline-gray-2 bg-surface-base text-ink-gray-7'
									"
									@click="
										pickingDate = false;
										form.due_date = choice.date;
									"
								>
									{{ choice.label }}
								</button>
								<button
									type="button"
									class="tap min-h-9 rounded-full border px-3.5 py-1.5 text-sm font-medium"
									:class="
										pickingDate
											? 'border-transparent bg-brand-soft text-brand-ink'
											: 'border-outline-gray-2 bg-surface-base text-ink-gray-7'
									"
									@click="pickingDate = true"
								>
									Date
								</button>
							</div>
						</FormField>
						<DateField
							v-if="pickingDate"
							v-model="form.due_date"
							:min="today"
							label="Due date"
						/>
						<p v-if="form.due_date" class="px-1 text-sm text-ink-gray-6">
							Creates a task for you: “{{ taskTitle }}” · due
							{{ dayjs(form.due_date).format("D MMM") }}
						</p>
					</template>
				</div>

				<div class="desk-card md:col-span-2 lg:col-span-1">
					<!-- 5. remarks, kept as a note on the deal -->
					<SectionLabel label="More details (optional)" />
					<textarea
						v-model="form.remarks"
						rows="3"
						maxlength="2000"
						class="field min-h-24 py-3"
						placeholder="Remarks: customer wants a softer hand feel than the last lot…"
						aria-label="Remarks"
					/>
					<p class="px-1 text-sm text-ink-gray-6">
						Stage is set to the first stage of the deal flow · Owner: you
					</p>
				</div>
			</div>
		</PageBody>

		<footer class="safe-bottom shrink-0 border-t border-outline-gray-1 bg-surface-base">
			<div class="page-frame">
				<div
					class="page-col flex flex-col gap-2 py-3 md:flex-row md:items-center md:justify-end md:gap-4"
					:class="!isRoomy && 'page-col-sm'"
				>
					<p v-if="error" role="alert" class="text-center text-sm text-ink-red-7">
						{{ error }}
					</p>
					<p v-else class="text-center text-sm text-ink-gray-5">{{ footerNote }}</p>
					<!-- a phone shows it once the form is filled: the buttons keep their room -->
					<Button
						v-if="isRoomy || ready"
						size="lg"
						class="btn-lg"
						:disabled="!ready || Boolean(saving)"
						@click="previewing = true"
					>
						<template #prefix><LucideEye class="size-4" /></template>
						Preview
					</Button>
					<div class="grid grid-cols-[2fr_3fr] gap-2 md:w-72 md:shrink-0">
						<Button
							size="lg"
							class="btn-lg"
							:disabled="!ready || Boolean(saving)"
							:loading="saving === 'quote'"
							@click="save('quote')"
						>
							Save &amp; quote
						</Button>
						<Button
							variant="solid"
							size="lg"
							class="btn-lg"
							:disabled="!ready || Boolean(saving)"
							:loading="saving === 'deal'"
							@click="save('deal')"
						>
							Save deal
						</Button>
					</div>
				</div>
			</div>
		</footer>

		<DealCustomerSheet
			v-model="customerSheet"
			:initial-text="customerText"
			@pick="pickCustomer"
			@new="newCustomer"
		/>
		<DealContactSheet
			v-model="contactSheet"
			:customer-name="customer?.customer_name || ''"
			:contacts="contacts"
			:selected="contact?.isNew ? '' : contact?.name || ''"
			:draft="contact?.isNew ? contact : null"
			@pick="pickContact"
			@new="pickNewContact"
		/>
		<ProductPicker
			v-model="fabricSheet"
			v-model:lines="lines"
			title="Add fabrics"
			:customer="customer?.isNew ? '' : customer?.name || ''"
			:subtitle="customer ? `For ${customer.customer_name}` : ''"
			deal
		/>
		<DealPreview
			v-if="ready"
			v-model="previewing"
			:deal="preview"
			:saving="saving"
			:error="error"
			@save="save"
		/>
	</div>
</template>

<script setup>
import dayjs from "dayjs";
import { Button } from "frappe-ui";
import { computed, reactive, ref } from "vue";
import { useRoute, useRouter } from "vue-router";
import DateField from "@/components/DateField.vue";
import ChoicePills from "@/components/ChoicePills.vue";
import DealContactSheet from "@/components/DealContactSheet.vue";
import DealCustomerSheet from "@/components/DealCustomerSheet.vue";
import DealFabricCard from "@/components/DealFabricCard.vue";
import DealFabricTable from "@/components/DealFabricTable.vue";
import DealPreview from "@/components/DealPreview.vue";
import ExistingRecord from "@/components/ExistingRecord.vue";
import FormField from "@/components/FormField.vue";
import InitialsAvatar from "@/components/InitialsAvatar.vue";
import PageBody from "@/components/PageBody.vue";
import ProductPicker from "@/components/ProductPicker.vue";
import SectionLabel from "@/components/SectionLabel.vue";
import { isRoomy } from "@/desktop";
import { refreshCounts } from "@/ui";
import { errorText, get, post } from "@/utils/api";
import { quantity, rupees } from "@/utils/format";
import {
	SOURCE_CHIPS,
	dueChoices,
	lastSaved,
	lineAmount,
	quoteRoute,
	shortDate,
	unitLabel,
} from "@/utils/quickDeal";

const route = useRoute();
const router = useRouter();
const today = dayjs().format("YYYY-MM-DD");

const options = reactive({ sources: [], next_actions: [], needs_closing_date: false });
const customer = ref(null); // { name, customer_name, territory, gstin } or { isNew, customer_name }
const details = ref(null); // the picked customer's card: long overdue, city, contacts
const loadingCustomer = ref(false);
const contact = ref(null); // a saved contact, or { isNew, first_name, mobile_no, ... }
const contactAuto = ref(false);
const lines = ref([]);
const form = reactive({
	source: "",
	expected_closure_date: "",
	next_action: "",
	due_date: "",
	remarks: "",
});
const pickingDate = ref(false);
const allSources = ref(false);

const customerSheet = ref(false);
const customerText = ref("");
const contactSheet = ref(false);
const fabricSheet = ref(false);
const previewing = ref(false);
const found = ref(null);
const saving = ref(""); // "deal" or "quote" while saving
const error = ref("");

const contacts = computed(() => details.value?.contacts || []);
const customerLine = computed(() => {
	if (customer.value?.isNew) return "New customer · set up after saving";
	const city = details.value?.city || customer.value?.territory;
	const gstin = customer.value?.gstin || details.value?.gstin;
	return [city, gstin ? `GSTIN ${gstin}` : "No GSTIN"].filter(Boolean).join(" · ");
});
const sourceChips = computed(() =>
	allSources.value ? options.sources : options.sources.slice(0, SOURCE_CHIPS)
);
const moreSources = computed(() => !allSources.value && options.sources.length > SOURCE_CHIPS);
const dealValue = computed(() => lines.value.reduce((sum, line) => sum + lineAmount(line), 0));
// "650 kg", or "" when the lines are in different units
const totalQty = computed(() => {
	const units = new Set(lines.value.map((line) => unitLabel(line.uom)));
	if (units.size !== 1) return "";
	const qty = lines.value.reduce((sum, line) => sum + (Number(line.qty) || 0), 0);
	return quantity(qty, [...units][0]);
});
const totalLine = computed(() => {
	const count = `${lines.value.length} ${lines.value.length === 1 ? "fabric" : "fabrics"}`;
	return [totalQty.value, count].filter(Boolean).join(" · ");
});
const taskTitle = computed(() => {
	const action = options.next_actions.find((row) => row.label === form.next_action);
	return (action?.task || "").replace("{0}", customer.value?.customer_name || "the customer");
});
const missing = computed(() =>
	[
		!customer.value && "customer",
		!contact.value && "contact",
		!lines.value.length && "fabric",
		lines.value.some((line) => !(line.qty > 0)) && "quantity",
		lines.value.some((line) => !(line.rate > 0)) && "rate",
		!form.source && "source",
		options.needs_closing_date && !form.expected_closure_date && "expected closing date",
		!form.next_action && "next action",
		form.next_action && !form.due_date && "due date",
	].filter(Boolean)
);
const ready = computed(() => !missing.value.length);
const footerNote = computed(() =>
	ready.value ? "All required fields done" : `Still needed: ${missing.value.join(", ")}`
);

// what the preview shows (DealPreview.vue)
const preview = computed(() => {
	const person = contact.value;
	const typed = [person.first_name, person.last_name].filter(Boolean).join(" ");
	return {
		customer: customer.value.customer_name,
		customerLine: customerLine.value,
		contact: person.full_name || typed || person.name || person.mobile_no,
		contactLine: [person.designation, person.mobile_no, person.email]
			.filter(Boolean)
			.join(" · "),
		lines: lines.value,
		totalQty: totalQty.value,
		value: dealValue.value,
		source: form.source,
		closing: form.expected_closure_date,
		nextAction: form.next_action,
		dueDate: form.due_date,
		remarks: form.remarks.trim(),
	};
});

function openCustomers(text = "") {
	customerText.value = text;
	customerSheet.value = true;
}

function searchCustomer(name) {
	found.value = null;
	openCustomers(name || "");
}

async function pickCustomer(row) {
	customerSheet.value = false;
	found.value = null;
	customer.value = row;
	contact.value = null;
	contactAuto.value = false;
	details.value = null;
	loadingCustomer.value = true;
	try {
		details.value = await get("sales_one.api.deal_capture.get_deal_customer", {
			name: row.name,
		});
		// the contact last used for this customer, else its main one
		const first = details.value.contacts[0];
		if (first && (first.last_deal || first.is_primary_contact)) {
			contact.value = first;
			contactAuto.value = true;
		}
	} catch (e) {
		error.value = errorText(e, "The customer couldn't be loaded. Try again.");
	} finally {
		loadingCustomer.value = false;
	}
}

function newCustomer(name) {
	customerSheet.value = false;
	found.value = null;
	customer.value = { isNew: true, name: "", customer_name: name };
	details.value = { contacts: [] };
	contact.value = null;
	contactAuto.value = false;
	contactSheet.value = true;
}

function pickContact(row) {
	contact.value = row;
	contactAuto.value = false;
	contactSheet.value = false;
}

function pickNewContact(person) {
	contact.value = { isNew: true, name: "", ...person };
	contactAuto.value = false;
	contactSheet.value = false;
}

function pickAction(action) {
	form.next_action = form.next_action === action ? "" : action;
	if (form.next_action && !form.due_date) form.due_date = dueChoices()[1].date;
}

async function save(then) {
	saving.value = then;
	error.value = "";
	found.value = null;
	const person = contact.value.isNew
		? {
				first_name: contact.value.first_name,
				last_name: contact.value.last_name,
				mobile_no: contact.value.mobile_no,
				email: contact.value.email,
				designation: contact.value.designation,
		  }
		: { contact: contact.value.name };
	try {
		const result = await post("sales_one.api.deal_capture.create_quick_deal", {
			values: {
				...(customer.value.isNew
					? { organization_name: customer.value.customer_name }
					: { customer: customer.value.name }),
				...person,
				source: form.source,
				next_action: form.next_action,
				due_date: form.due_date,
				expected_closure_date: form.expected_closure_date,
				remarks: form.remarks,
				items: lines.value.map((line) => ({
					item_code: line.item_code,
					qty: line.qty,
					rate: line.rate,
				})),
			},
		});
		if (result.existing) {
			found.value = result.existing;
			previewing.value = false;
			window.scrollTo({ top: 0, behavior: "smooth" });
			return;
		}
		refreshCounts();
		lastSaved.value = { ...result, uom: unitOfAll() };
		if (then === "quote") router.replace(quoteRoute(result));
		else router.replace({ name: "DealSaved", params: { name: result.name } });
	} catch (e) {
		error.value = errorText(e, "The deal couldn't be saved. Try again.");
	} finally {
		saving.value = "";
	}
}

function unitOfAll() {
	const units = new Set(lines.value.map((line) => unitLabel(line.uom)));
	return units.size === 1 ? [...units][0] : "";
}

get("sales_one.api.deal_capture.get_deal_options")
	.then((result) => Object.assign(options, result))
	.catch((e) => (error.value = errorText(e, "The form's choices couldn't be loaded.")));
// from the lead form: a number that belongs to an organisation's contact
if (route.query.organization) openCustomers(route.query.organization);
// from a customer's page
if (route.query.doctype === "Customer" && route.query.name)
	pickCustomer({ name: route.query.name, customer_name: route.query.title || route.query.name });
// from Stock or Ask AI: the item starts the list, with the quantity asked about
if (route.query.item) addItem(String(route.query.item), route.query.qty);

async function addItem(code, qty) {
	try {
		const { rows } = await get("sales_one.api.stock.search_items", { text: code });
		const item = rows.find((row) => row.name === code);
		if (!item || lines.value.some((line) => line.item_code === code)) return;
		lines.value.push({
			item_code: item.name,
			item_name: item.item_name || item.name,
			fabric: item.commercial_name || "",
			description: item.description || "",
			colour: item.color || "",
			width: item.width || "",
			uom: item.stock_uom,
			available: item.available,
			rate: item.rate || null,
			list_rate: item.rate || null,
			qty: Number(qty) || null,
		});
	} catch {
		/* the salesperson adds the item by hand */
	}
}
</script>
