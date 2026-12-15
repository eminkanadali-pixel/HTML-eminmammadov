<script setup lang="ts">
import { onMounted, ref } from "vue";
import {
  getNotificationSettings,
  getSystemInfo,
  saveNotificationSettings,
  type SystemInfo,
} from "@/api/client";
import { STATIC_MODE, clearStaticCache } from "@/api/static";
import {
  GH_REPO,
  getGhToken,
  setGhToken,
  triggerGithubUpdate,
  verifyGhToken,
} from "@/lib/staticSync";
import { TABS } from "@/lib/tabs";
import { showToast } from "@/composables/useToast";
import {
  THEME_ACCENTS,
  useDensity,
  useTheme,
  type ThemeAccent,
  type ThemeMode,
} from "@/composables/useUi";
import { useSettings, type ItemsViewMode } from "@/composables/useSettings";
import BaseButton from "@/components/ui/BaseButton.vue";
import BaseSelect from "@/components/ui/BaseSelect.vue";
import BaseToggle from "@/components/ui/BaseToggle.vue";
import BaseInput from "@/components/ui/BaseInput.vue";

const isStatic = STATIC_MODE;
const { mode, accent, setMode, setAccent } = useTheme();
const { density, set: setDensity } = useDensity();
const settings = useSettings();

const keywordsText = ref("");
const blacklistText = ref("");
const boostText = ref("");
const interestText = ref("");
const cityText = ref("");
const sourceTypes = ref<string[]>([]);
const showClosed = ref(false);
const SHOW_CLOSED_KEY = "panel2_show_closed_v1";
const notifyLoading = ref(false);
const notifyError = ref("");
const notifySaving = ref(false);
const systemInfo = ref<SystemInfo | null>(null);
const ghToken = ref(getGhToken());
const ghSaving = ref(false);
const ghSyncing = ref(false);
const ghMsg = ref("");

const THEME_MODES: { value: ThemeMode; label: string }[] = [
  { value: "light", label: "İşıqlı" },
  { value: "dark", label: "Qaranlıq" },
  { value: "system", label: "Sistem" },
];
const ACCENT_LABELS: Record<ThemeAccent, string> = {
  amber: "Narıncı",
  indigo: "İndiqo",
  ocean: "Okean",
  emerald: "Zümrüd",
  rose: "Qızılgül",
};
const VIEW_OPTIONS: { value: ItemsViewMode; label: string }[] = [
  { value: "cards", label: "Kart görünüşü" },
  { value: "table", label: "Cədvəl görünüşü" },
  { value: "compact", label: "Sıx siyahı" },
];
const START_OPTIONS = TABS.map((tab) => ({ value: tab.id, label: tab.label }));

async function saveGhToken() {
  setGhToken(ghToken.value);
  if (!ghToken.value.trim()) {
    ghMsg.value = "Açar silindi.";
    return;
  }
  ghSaving.value = true;
  ghMsg.value = "Açar yoxlanılır…";
  const check = await verifyGhToken(ghToken.value);
  ghMsg.value = check.ok
    ? `Açar saxlanıldı. ${check.message}`
    : `Açar saxlanıldı, amma yoxlama alınmadı: ${check.message}`;
  ghSaving.value = false;
}

async function runGhSync() {
  if (ghSyncing.value) return;
  setGhToken(ghToken.value);
  ghSyncing.value = true;
  ghMsg.value = "Bulud yeniləməsi başladılır…";
  const result = await triggerGithubUpdate((message) => {
    ghMsg.value = message;
  });
  ghMsg.value = result.message;
  ghSyncing.value = false;
  if (result.ok) {
    clearStaticCache();
    window.setTimeout(() => window.location.reload(), 700);
  }
}

function loadNotify() {
  if (isStatic) return;
  notifyLoading.value = true;
  notifyError.value = "";
  getNotificationSettings()
    .then((data) => {
      keywordsText.value = (data.keywords || []).join(", ");
      blacklistText.value = (data.blacklist_keywords || []).join(", ");
      boostText.value = (data.boost_keywords || []).join(", ");
      interestText.value = (data.interest_keywords || []).join(", ");
      cityText.value = data.city || "";
      sourceTypes.value = data.source_types || [];
    })
    .catch((cause) => {
      notifyError.value = cause instanceof Error ? cause.message : "Yüklənmədi";
    })
    .finally(() => {
      notifyLoading.value = false;
    });
}

function splitList(value: string): string[] {
  return value
    .split(/[,\n;]+/)
    .map((part) => part.trim())
    .filter(Boolean);
}

function splitKeywords(): string[] {
  return splitList(keywordsText.value);
}

async function saveNotify() {
  if (notifySaving.value) return;
  notifySaving.value = true;
  notifyError.value = "";
  try {
    const data = await saveNotificationSettings(splitKeywords(), {
      blacklistKeywords: splitList(blacklistText.value),
      boostKeywords: splitList(boostText.value),
      interestKeywords: splitList(interestText.value),
      city: cityText.value.trim(),
      sourceTypes: sourceTypes.value,
    });
    keywordsText.value = (data.keywords || []).join(", ");
    blacklistText.value = (data.blacklist_keywords || []).join(", ");
    boostText.value = (data.boost_keywords || []).join(", ");
    interestText.value = (data.interest_keywords || []).join(", ");
    cityText.value = data.city || "";
    sourceTypes.value = data.source_types || [];
    showToast("Bildiriş və söz qaydaları saxlanıldı", { type: "success" });
  } catch (cause) {
    notifyError.value = cause instanceof Error ? cause.message : "Saxlanmadı";
  } finally {
    notifySaving.value = false;
  }
}

function setStart(tab: string) {
  settings.setStartTab(tab);
  showToast("İlkin səhifə seçildi", { type: "success" });
}

function setAnimations(value: boolean) {
  settings.setAnimations(value);
}

function setReduceMotion(value: boolean) {
  setAnimations(!value);
}

function toggleSourceType(value: string) {
  sourceTypes.value = sourceTypes.value.includes(value)
    ? sourceTypes.value.filter((item) => item !== value)
    : [...sourceTypes.value, value];
}

function setShowClosed(value: boolean) {
  showClosed.value = value;
  try {
    localStorage.setItem(SHOW_CLOSED_KEY, value ? "1" : "0");
  } catch {
    // localStorage əlçatmazsa susdurulur
  }
}

onMounted(() => {
  settings.init();
  try {
    showClosed.value = localStorage.getItem(SHOW_CLOSED_KEY) === "1";
  } catch {
    showClosed.value = false;
  }
  loadNotify();
  if (!isStatic) {
    getSystemInfo()
      .then((info) => {
        systemInfo.value = info;
      })
      .catch(() => {
        systemInfo.value = null;
      });
  }
});
</script>

<template>
  <section class="settings-view">
    <div class="section-head">
      <div>
        <span class="eyebrow">ŞƏXSİ AYARLAR</span>
        <h2>Ayarlar</h2>
      </div>
    </div>

    <div class="settings-grid">
      <div class="panel settings-panel">
        <h3>Görünüş</h3>
        <div class="setting-row">
          <div>
            <b>Tema rejimi</b>
            <small>İşıqlı, qaranlıq və ya sistem temasına uyğun.</small>
          </div>
          <div class="segmented" role="group" aria-label="Tema rejimi">
            <button
              v-for="option in THEME_MODES"
              :key="option.value"
              type="button"
              class="seg-btn"
              :class="{ on: mode === option.value }"
              :aria-pressed="mode === option.value"
              @click="setMode(option.value)"
            >
              {{ option.label }}
            </button>
          </div>
        </div>
        <div class="setting-row">
          <div>
            <b>Vurğu rəngi</b>
            <small>Düymə və aktiv elementlərin rəngi.</small>
          </div>
          <div class="accent-swatches" role="group" aria-label="Vurğu rəngi">
            <button
              v-for="name in THEME_ACCENTS"
              :key="name"
              type="button"
              class="accent-swatch"
              :class="[`sw-${name}`, { on: accent === name }]"
              :title="ACCENT_LABELS[name]"
              :aria-label="ACCENT_LABELS[name]"
              :aria-pressed="accent === name"
              @click="setAccent(name)"
            />
          </div>
        </div>
        <div class="setting-row">
          <div>
            <b>Sıxlıq rejimi</b>
            <small>Kompakt rejimdə daha çox məlumat ekrana sığır.</small>
          </div>
          <div class="segmented" role="group" aria-label="Sıxlıq rejimi">
            <button
              type="button"
              class="seg-btn"
              :class="{ on: density === 'comfortable' }"
              :aria-pressed="density === 'comfortable'"
              @click="setDensity('comfortable')"
            >
              Geniş
            </button>
            <button
              type="button"
              class="seg-btn"
              :class="{ on: density === 'compact' }"
              :aria-pressed="density === 'compact'"
              @click="setDensity('compact')"
            >
              Sıx
            </button>
          </div>
        </div>
        <div class="setting-row">
          <div>
            <b>Hərəkəti azalt</b>
            <small
              >Keçid və animasiyaları söndürür. Sistemin “hərəkəti azalt” ayarı həmişə nəzərə
              alınır.</small
            >
          </div>
          <BaseToggle
            :model-value="!settings.animations.value"
            label="Hərəkəti azalt"
            @update:model-value="setReduceMotion"
          />
        </div>
      </div>

      <div class="panel settings-panel">
        <h3>İş axını</h3>
        <div class="setting-row">
          <div>
            <b>İlkin açılan səhifə</b>
            <small>URL-də hash olmadıqda açılacaq bölmə.</small>
          </div>
          <div class="setting-control">
            <BaseSelect
              :model-value="settings.startTab.value"
              :options="START_OPTIONS"
              label="İlkin səhifə"
              @update:model-value="setStart"
            />
          </div>
        </div>
        <div class="setting-row">
          <div>
            <b>Elanların ilkin görünüşü</b>
            <small>Elanlar bölməsi ilk açılanda hansı görünüş olsun.</small>
          </div>
          <div class="segmented" role="group" aria-label="Elan görünüşü">
            <button
              v-for="option in VIEW_OPTIONS"
              :key="option.value"
              type="button"
              class="seg-btn"
              :class="{ on: settings.itemsView.value === option.value }"
              :aria-pressed="settings.itemsView.value === option.value"
              @click="settings.setItemsView(option.value)"
            >
              {{ option.label }}
            </button>
          </div>
        </div>
      </div>

      <div v-if="isStatic" class="panel settings-panel">
        <h3>Bulud yeniləməsi</h3>
        <p class="note">
          Statik PWA məlumatları GitHub Actions ilə buludda yenilənir. Aşağıdakı açarı bir dəfə
          əlavə etsəniz, yuxarıdakı “Yenilə” düyməsi və ya “İndi yenilə” ilə yeniləməni dərhal
          özünüz başlada bilərsiniz.
        </p>
        <BaseInput
          :model-value="ghToken"
          label="GitHub fine-grained açarı (token)"
          type="password"
          placeholder="github_pat_…"
          @update:model-value="ghToken = $event"
        />
        <p class="note">
          Açar yalnız bu cihazda saxlanılır.
          <a
            href="https://github.com/settings/personal-access-tokens/new"
            target="_blank"
            rel="noopener noreferrer"
            >Yeni açar yarat</a
          >
          → Repository access: <b>Only select repositories</b> → <b>{{ GH_REPO }}</b>; Permissions →
          <b>Actions: Read and write</b>.
        </p>
        <p v-if="ghMsg" class="note" aria-live="polite">{{ ghMsg }}</p>
        <div class="ai-actions">
          <BaseButton size="sm" icon="check" :loading="ghSaving" @click="saveGhToken">
            Açarı saxla
          </BaseButton>
          <BaseButton
            size="sm"
            variant="primary"
            icon="refresh"
            :loading="ghSyncing"
            @click="runGhSync"
          >
            İndi yenilə
          </BaseButton>
        </div>
      </div>

      <div class="panel settings-panel">
        <h3>Telegram bildirişləri</h3>
        <p class="note">
          Yeni elanlar üçün açar söz filtri. Vergüllə ayırın; yalnız uyğun elanlar göndərilir.
        </p>
        <p v-if="isStatic" class="note">
          Bildiriş ayarları yalnız lokal tətbiqin bildiriş skriptləri üçün nəzərdə tutulub.
        </p>
        <template v-else>
          <p v-if="notifyLoading" class="note">Yüklənir…</p>
          <template v-else>
            <BaseInput
              :model-value="keywordsText"
              label="Bildiriş açar sözləri"
              placeholder="python, remote, scholarship"
              :error="notifyError"
              @update:model-value="keywordsText = $event"
            />
            <BaseInput
              :model-value="interestText"
              label="Maraq sahəsi açar sözləri (vakansiya vidceti)"
              placeholder="python, bank, market, mühəndis"
              @update:model-value="interestText = $event"
            />
            <BaseInput
              :model-value="cityText"
              label="Şəhər"
              placeholder="Bakı"
              @update:model-value="cityText = $event"
            />
            <div class="setting-row">
              <div>
                <b>Mənbə növü (vakansiya vidceti)</b>
                <small>Yalnız seçilən vakansiya mənbəyi növləri göstərilir.</small>
              </div>
              <div class="segmented" role="group" aria-label="Mənbə növü">
                <button
                  type="button"
                  class="seg-btn"
                  :class="{ on: sourceTypes.includes('jobs_az') }"
                  :aria-pressed="sourceTypes.includes('jobs_az')"
                  @click="toggleSourceType('jobs_az')"
                >
                  Yerli vakansiya
                </button>
                <button
                  type="button"
                  class="seg-btn"
                  :class="{ on: sourceTypes.includes('jobs_remote') }"
                  :aria-pressed="sourceTypes.includes('jobs_remote')"
                  @click="toggleSourceType('jobs_remote')"
                >
                  Uzaqdan / xarici
                </button>
              </div>
            </div>
            <div class="setting-row">
              <div>
                <b>Bağlanmış elanları göstər</b>
                <small>Mənbədən silinmiş (“bağlanıb”) elanları siyahıda da göstər.</small>
              </div>
              <BaseToggle
                :model-value="showClosed"
                label="Bağlanmış elanları göstər"
                @update:model-value="setShowClosed"
              />
            </div>
            <BaseInput
              :model-value="blacklistText"
              label="Qara siyahı sözləri (elanları gizlət)"
              placeholder="reklam, klikbeyt, promo"
              @update:model-value="blacklistText = $event"
            />
            <BaseInput
              :model-value="boostText"
              label="Üstünlük sözləri (+10 bal)"
              placeholder="python, süni intellekt, təqaüd"
              @update:model-value="boostText = $event"
            />
            <p class="note">
              Bu sözlər eyni fayldan götürülür: qara siyahıya düşən başlıqlar atılır, üstünlük
              sözləri olan xəbərlər daha yüksək bal alır.
            </p>
            <div class="ai-actions">
              <BaseButton
                size="sm"
                variant="primary"
                icon="check"
                :loading="notifySaving"
                @click="saveNotify"
              >
                Yadda saxla
              </BaseButton>
            </div>
          </template>
        </template>
      </div>

      <div class="panel settings-panel">
        <h3>Sistem</h3>
        <p class="note">
          Şəxsi Köməkçi 2.0 ·
          {{ isStatic ? "Statik (GitHub Pages) rejimi" : "Lokal server rejimi" }}
        </p>
        <template v-if="systemInfo">
          <div class="mini-stats">
            <span
              ><b>v{{ systemInfo.version }}</b> versiya</span
            >
            <span
              ><b>{{ systemInfo.migration_version }}</b> DB migrasiyası</span
            >
            <span
              ><b>{{ systemInfo.python }}</b> Python</span
            >
            <span
              ><b>{{ systemInfo.backups.length }}</b> yedək</span
            >
          </div>
          <p class="note">Yedək qovluğu: {{ systemInfo.backup_dir }}</p>
        </template>
        <p v-else-if="!isStatic" class="note">Sistem məlumatı əlçatan deyil.</p>
      </div>
    </div>
  </section>
</template>
