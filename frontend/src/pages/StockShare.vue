<template>
	<div class="flex min-h-0 flex-1 flex-col">
		<PageBody
			title="Send to customer"
			:subtitle="subtitle"
			back="Stock"
			:back-to="{ name: 'Stock' }"
			width="md"
		>
			<p
				v-if="!stockList.lines.length"
				class="rounded-card bg-surface-gray-1 px-4 py-3.5 text-base text-ink-gray-7"
			>
				Your stock list is empty. On the Stock page, tap “Tick to share” and tick the
				colours to send.
			</p>

			<template v-else>
				<FormField
					v-slot="{ id }"
					label="Customer"
					hint="Saved with the share, so the team knows who got this stock."
				>
					<CustomerPicker :id="id" v-model="customer" />
				</FormField>

				<div class="flex items-center gap-3">
					<span class="text-sm font-medium text-ink-gray-7">Format</span>
					<ChoicePills
						:model-value="format"
						:options="FORMATS"
						@update:model-value="format = $event || format"
					/>
				</div>

				<div v-if="loading" class="flex flex-col gap-2" aria-busy="true">
					<div
						v-for="n in 4"
						:key="n"
						class="h-10 animate-pulse rounded-field bg-surface-gray-2"
					/>
				</div>
				<div v-else-if="error" class="panel flex flex-col items-start gap-3 p-5">
					<p class="text-base text-ink-gray-8">{{ error }}</p>
					<Button @click="load()">Try again</Button>
				</div>

				<template v-else>
					<!-- what the customer gets: quantities capped at 500+ and 1000+ -->
					<section
						class="panel flex flex-col gap-3 p-4"
						aria-label="What the customer gets"
					>
						<h2 class="text-sm font-semibold text-ink-gray-9">{{ title }}</h2>
						<div
							v-for="group in groups"
							:key="`${group.fabric}/${group.uom}`"
							class="flex flex-col"
						>
							<h3 class="pb-1 text-sm font-semibold text-ink-gray-8">
								{{ group.fabric }} ({{ group.uom }})
							</h3>
							<div
								v-for="row in group.rows"
								:key="row.colour"
								class="flex min-h-11 items-center gap-2.5 border-t border-outline-gray-1"
							>
								<ColourDot :hex="row.hex" class="!size-5" />
								<span class="min-w-0 flex-1 break-words text-base text-ink-gray-9">
									{{ row.colour || "No colour" }}
								</span>
								<span class="flex shrink-0 flex-col items-end">
									<span
										class="text-sm font-semibold"
										:class="
											row.available > 0
												? 'text-ink-gray-9'
												: 'text-ink-red-7'
										"
										>{{ customerQuantity(row.available) }}</span
									>
									<!-- the exact figure is for the Sales Person only -->
									<span
										v-if="row.available >= 500"
										class="text-xs tabular-nums text-ink-gray-6"
										>you see {{ quantity(row.available) }}</span
									>
								</span>
								<button
									type="button"
									class="tap grid size-8 shrink-0 place-items-center rounded-full text-ink-gray-6 hover:bg-surface-gray-2"
									:aria-label="`Take ${
										row.colour || 'this colour'
									} off the list`"
									@click="remove(row)"
								>
									<LucideX class="size-4" />
								</button>
							</div>
						</div>
						<p class="text-sm text-ink-gray-6">
							Stock changes daily. Please confirm before ordering.
						</p>
					</section>
					<p v-if="missing" class="text-sm text-ink-gray-6">
						{{ missing }} ticked {{ missing === 1 ? "line is" : "lines are" }} left
						out: the item is gone, or you can't see it.
					</p>
					<p
						class="flex items-start gap-2 rounded-field bg-surface-amber-2 px-3 py-2 text-sm text-ink-amber-8"
					>
						<LucideTriangleAlert class="mt-0.5 size-4 shrink-0" aria-hidden="true" />
						300 kg and above is made to order, not ready stock.
					</p>
				</template>
			</template>
		</PageBody>

		<!-- how to send it -->
		<div
			v-if="groups.length && !loading && !error"
			class="safe-bottom flex shrink-0 flex-col gap-2 border-t border-outline-gray-2 bg-surface-base px-4 py-3"
		>
			<div v-if="format === 'Text'" class="flex gap-2">
				<Button
					v-if="boot.has_inbox"
					variant="solid"
					size="lg"
					class="btn-round flex-1"
					:loading="sending === 'WhatsApp'"
					@click="send('WhatsApp')"
				>
					<template #prefix><LucideMessageCircle class="size-4" /></template>
					WhatsApp
				</Button>
				<Button
					v-if="boot.has_mail"
					size="lg"
					class="btn-round flex-1"
					:loading="sending === 'Email'"
					@click="send('Email')"
				>
					<template #prefix><LucideMail class="size-4" /></template>
					Email
				</Button>
				<Button
					size="lg"
					class="btn-round flex-1"
					:variant="boot.has_inbox ? 'subtle' : 'solid'"
					:loading="sending === 'Other'"
					@click="send('Other')"
				>
					<template #prefix><LucideShare class="size-4" /></template>
					{{ canShare ? "More" : "Copy" }}
				</Button>
			</div>
			<Button
				v-else
				variant="solid"
				size="lg"
				class="btn-round"
				:loading="sending === 'Other'"
				@click="send('Other')"
			>
				<template #prefix><LucideImage class="size-4" /></template>
				{{ canShareFiles ? "Share the image" : "Save the image" }}
			</Button>
		</div>
	</div>
</template>

<script setup>
// The send screen of the stock list: the lines ticked on the Stock page, as the customer will get
// them (quantities capped), sent as text or as a picture. Every send is logged with its exact
// quantities (sales_one/stock_share.py).
import { Button } from "frappe-ui";
import { computed, ref, watch } from "vue";
import ChoicePills from "@/components/ChoicePills.vue";
import ColourDot from "@/components/ColourDot.vue";
import CustomerPicker from "@/components/CustomerPicker.vue";
import FormField from "@/components/FormField.vue";
import PageBody from "@/components/PageBody.vue";
import { boot } from "@/boot";
import { openCompose } from "@/ui";
import { errorText, get, post } from "@/utils/api";
import { quantity } from "@/utils/format";
import { stockImage } from "@/utils/stockImage";
import { byFabric, removeStockLine, stockList } from "@/utils/stockList";
import { customerQuantity, shareText, shareTitle } from "@/utils/stockShare";
import { toast } from "@/utils/toast";

const FORMATS = ["Text", "Image"];
const IMAGE_NAME = "pranera-stock.png";
const customer = ref(null);
const format = ref("Text");
const rows = ref([]);
const loading = ref(false);
const error = ref("");
// the channel being sent on, while its button waits
const sending = ref("");
const title = shareTitle();

const pairs = computed(() => stockList.lines.map((line) => [line.fabric, line.colour]));
const groups = computed(() => byFabric(rows.value));
const missing = computed(() => (loading.value ? 0 : stockList.lines.length - rows.value.length));
const subtitle = computed(() => {
	const lines = rows.value.length;
	if (!lines) return "";
	const fabrics = groups.value.length;
	return `${lines} ${lines === 1 ? "line" : "lines"} · ${fabrics} ${
		fabrics === 1 ? "fabric" : "fabrics"
	}`;
});
const canShare = typeof navigator.share === "function";
const canShareFiles = computed(
	() =>
		canShare &&
		!!navigator.canShare?.({ files: [new File([], IMAGE_NAME, { type: "image/png" })] })
);

// today's numbers for the ticked lines: the list keeps names, not figures
async function load() {
	if (!pairs.value.length) return (rows.value = []);
	loading.value = true;
	error.value = "";
	try {
		rows.value = await get("sales_one.api.stock.get_stock_list", {
			pairs: JSON.stringify(pairs.value),
		});
	} catch (e) {
		error.value = errorText(e, "The stock list couldn't be loaded. Check your connection.");
	} finally {
		loading.value = false;
	}
}

function remove(row) {
	removeStockLine(row.fabric, row.colour);
	rows.value = rows.value.filter((other) => other !== row);
}

async function send(channel) {
	sending.value = channel;
	try {
		const sent = await hand(channel);
		if (sent) await log(channel);
	} catch (e) {
		toast.error(errorText(e, "The stock list couldn't be sent. Try again."));
	} finally {
		sending.value = "";
	}
}

// Hand the list to the channel. False when the Sales Person backed out of the phone's share sheet.
async function hand(channel) {
	const text = shareText(groups.value);
	if (format.value === "Image") return shareImage();
	if (channel === "WhatsApp") return openCompose("whatsapp", { text }) || true;
	if (channel === "Email") return openCompose("email", { text, subject: title }) || true;
	if (!canShare) {
		await navigator.clipboard.writeText(text);
		toast.success("Copied. Paste it where you want to send it.");
		return true;
	}
	return shared({ text });
}

async function shareImage() {
	const blob = await stockImage(title, groups.value);
	const file = new File([blob], IMAGE_NAME, { type: "image/png" });
	if (canShareFiles.value) return shared({ files: [file] });
	const link = document.createElement("a");
	link.href = URL.createObjectURL(blob);
	link.download = IMAGE_NAME;
	link.click();
	URL.revokeObjectURL(link.href);
	toast.success("Image saved. Attach it where you want to send it.");
	return true;
}

async function shared(data) {
	try {
		await navigator.share(data);
		return true;
	} catch (e) {
		// closing the share sheet is not an error
		if (e?.name === "AbortError") return false;
		throw e;
	}
}

// the share log: the list is noted when it is handed to the channel
async function log(channel) {
	await post("sales_one.api.stock.log_stock_share", {
		pairs: JSON.stringify(rows.value.map((row) => [row.fabric, row.colour])),
		channel,
		share_format: format.value,
		customer: customer.value?.name || null,
	});
}

watch(
	() => stockList.lines.length,
	(now, before) => now > before && load()
);
load();
</script>
