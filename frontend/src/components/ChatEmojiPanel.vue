<template>
	<!-- WhatsApp's emoji keyboard: tabs, then the emoji; the ones used last come first -->
	<div class="flex h-72 flex-col bg-wa-panel" role="dialog" aria-label="Emoji">
		<div class="flex shrink-0 border-b border-wa-divider px-1" role="tablist">
			<button
				v-for="group in groups"
				:key="group.key"
				type="button"
				role="tab"
				class="grid h-11 flex-1 place-items-center border-b-2 text-xl"
				:class="tab === group.key ? 'border-wa-green' : 'border-transparent opacity-60'"
				:aria-selected="tab === group.key"
				:aria-label="group.label"
				@click="tab = group.key"
			>
				<LucideClock v-if="group.key === 'recent'" class="size-5 text-wa-icon" />
				<template v-else>{{ group.emoji[0] }}</template>
			</button>
		</div>
		<div class="min-h-0 flex-1 overflow-y-auto px-2 py-2">
			<p v-if="!shown.length" class="px-2 py-6 text-center text-sm text-wa-muted">
				Emoji you use show here.
			</p>
			<div class="grid grid-cols-8 sm:grid-cols-10">
				<button
					v-for="emoji in shown"
					:key="emoji"
					type="button"
					class="grid aspect-square place-items-center rounded-lg text-[1.625rem] hover:bg-wa-chip"
					:aria-label="emoji"
					@click="pick(emoji)"
				>
					{{ emoji }}
				</button>
			</div>
		</div>
	</div>
</template>

<script setup>
// The emoji a sales chat needs, with no extra library: a phone's keyboard has the rest.
import { computed, ref } from "vue";

const emit = defineEmits(["pick"]);

const RECENT_KEY = "sales_one_recent_emoji";
const RECENT_MAX = 24;
const list = (text) => text.split(" ");
const GROUPS = [
	{
		key: "smileys",
		label: "Smileys",
		emoji: list(
			"😀 😃 😄 😁 😆 😅 😂 🤣 😊 😇 🙂 😉 😌 😍 🥰 😘 😋 😛 😜 🤪 😎 🤩 🥳 😏 😒 😞 😔 😟 😕 🙁 😣 😖 😫 😩 🥺 😢 😭 😤 😠 😡 🤯 😳 😱 😨 😰 😥 😓 🤗 🤔 🤭 🤫 😶 😐 😑 😬 🙄 😯 😴 🤤 😷 🤒 🤕"
		),
	},
	{
		key: "gestures",
		label: "People and gestures",
		emoji: list(
			"👍 👎 👌 🤌 ✌️ 🤞 🤝 🙏 👏 🙌 👐 🤲 👋 🤙 💪 👉 👈 👆 👇 ☝️ ✋ 🖐️ ✍️ 🫡 🙋 🙆 🙅 🤷 🤦 💁 👨‍💼 👩‍💼 🧑‍🏭 🚚 🧵 🪡 🧶"
		),
	},
	{
		key: "hearts",
		label: "Hearts and symbols",
		emoji: list(
			"❤️ 🧡 💛 💚 💙 💜 🤍 🖤 💯 ✅ ☑️ ✔️ ❌ ❗ ❓ ⚠️ 🔥 ⭐ 🌟 ✨ 🎉 🎊 🏆 🥇 🔔 📌 📍 🔴 🟢 🟡 🔵 ⬆️ ⬇️ ➡️ ⬅️ 🔁 🆗 🆕 🆓"
		),
	},
	{
		key: "work",
		label: "Work and objects",
		emoji: list(
			"📦 🏭 🏬 🚛 🚚 ✈️ 🚢 📄 📃 📑 🧾 📋 📊 📈 📉 💰 💵 💳 🏦 🧮 📅 🗓️ ⏰ ⌛ 📞 ☎️ 📱 💻 🖨️ 📧 ✉️ 📨 📝 ✏️ 🖊️ 🔖 🏷️ 🔍 🔒 🔑 👕 👚 👔 🧥 👗 🧦 🧢"
		),
	},
	{
		key: "nature",
		label: "Nature and food",
		emoji: list(
			"☀️ 🌤️ ⛅ 🌧️ ⛈️ 🌈 🌙 🌸 🌺 🌻 🌹 🌱 🌿 🍀 🌾 ☘️ 🍎 🍌 🍊 🥭 🍉 🍇 🥥 🍚 🍛 🍲 🥘 🍪 🍰 🎂 ☕ 🍵 🥤 🧃"
		),
	},
];

const recent = ref(readRecent());
const tab = ref(recent.value.length ? "recent" : "smileys");

const groups = computed(() => [
	{ key: "recent", label: "Recent", emoji: recent.value },
	...GROUPS,
]);
const shown = computed(() => groups.value.find((g) => g.key === tab.value)?.emoji || []);

function pick(emoji) {
	recent.value = [emoji, ...recent.value.filter((e) => e !== emoji)].slice(0, RECENT_MAX);
	try {
		localStorage.setItem(RECENT_KEY, JSON.stringify(recent.value));
	} catch {
		// private mode: the recent row lasts until the page closes
	}
	emit("pick", emoji);
}

function readRecent() {
	try {
		const saved = JSON.parse(localStorage.getItem(RECENT_KEY) || "[]");
		return Array.isArray(saved) ? saved.slice(0, RECENT_MAX) : [];
	} catch {
		return [];
	}
}
</script>
