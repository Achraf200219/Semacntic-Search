<script setup>
import { ref, watch } from "vue";

const props = defineProps({
  query: {
    type: String,
    default: "",
  },
});

const emit = defineEmits(["search"]);

const searchQuery = ref("");
const semanticResults = ref([]);
const keywordResults = ref([]);
const isLoading = ref(false);
const hasSearched = ref(false);

const handleSearch = async () => {
  if (!searchQuery.value.trim()) return;

  isLoading.value = true;
  hasSearched.value = true;

  try {
    const response = await fetch(
      `/api/compare-search?q=${encodeURIComponent(searchQuery.value)}`
    );
    const data = await response.json();

    semanticResults.value = data.semantic || [];
    keywordResults.value = data.keyword || [];

    emit("search", searchQuery.value);
  } catch (error) {
    console.error("Error comparing search:", error);
  } finally {
    isLoading.value = false;
  }
};

// Demo queries for "Sense vs Letters" demonstration
const demoQueries = [
  { query: "moyen de transport", description: "Trouve vélo, voiture, train..." },
  { query: "animal domestique", description: "Trouve chien, chat, lapin..." },
  { query: "sentiment positif", description: "Trouve joie, bonheur, amour..." },
  { query: "problème de santé", description: "Trouve maladie, symptômes..." },
];

const runDemo = (query) => {
  searchQuery.value = query;
  handleSearch();
};

const getSnippet = (content) => {
  return content?.slice(0, 150) + "..." || "";
};

const selectedDoc = ref(null);
const selectedDocIndex = ref(null);
const selectedDocType = ref(null);

const openDocument = (result, index, type) => {
  selectedDoc.value = result;
  selectedDocIndex.value = index;
  selectedDocType.value = type;
};

const closeDocument = () => {
  selectedDoc.value = null;
  selectedDocIndex.value = null;
  selectedDocType.value = null;
};

const highlightTerms = (text, terms) => {
  if (!text || !terms) return text;
  let result = text;
  const searchTerms = terms.toLowerCase().split(" ");
  searchTerms.forEach((term) => {
    if (term.length > 2) {
      const regex = new RegExp(`(${term})`, "gi");
      result = result.replace(regex, '<mark class="bg-yellow-200 px-0.5 rounded">$1</mark>');
    }
  });
  return result;
};
</script>

<template>
  <div class="bg-white rounded-xl border border-slate-200 p-6">
    <h3 class="text-xl font-bold text-slate-800 mb-4">
      Comparaison : Sémantique vs Mots-clés
    </h3>

    <p class="text-sm text-slate-600 mb-4">
      Comparez les résultats de la recherche <strong>sémantique</strong> (basée sur le sens)
      avec la recherche <strong>par mots-clés</strong> (correspondance exacte).
    </p>

    <!-- Search input -->
    <div class="mb-6">
      <div class="flex gap-2">
        <input
          v-model="searchQuery"
          type="text"
          placeholder="Tapez votre recherche..."
          class="flex-1 px-4 py-3 border-2 border-slate-200 rounded-xl focus:outline-none focus:border-blue-500 transition-colors"
          @keyup.enter="handleSearch"
        />
        <button
          @click="handleSearch"
          :disabled="isLoading"
          class="px-6 py-3 bg-gradient-to-r from-blue-600 to-purple-600 text-white rounded-xl font-medium hover:from-blue-700 hover:to-purple-700 transition-all disabled:opacity-50"
        >
          {{ isLoading ? "..." : "Comparer" }}
        </button>
      </div>

      <!-- Demo queries -->
      <div class="mt-3 flex flex-wrap gap-2">
        <span class="text-xs text-slate-500">Essayez :</span>
        <button
          v-for="demo in demoQueries"
          :key="demo.query"
          @click="runDemo(demo.query)"
          class="text-xs px-3 py-1 bg-slate-100 hover:bg-slate-200 text-slate-700 rounded-full transition-colors"
          :title="demo.description"
        >
          {{ demo.query }}
        </button>
      </div>
    </div>

    <!-- Results comparison -->
    <div v-if="hasSearched" class="grid md:grid-cols-2 gap-4">
      <!-- Keyword Search Results -->
      <div class="border border-orange-200 rounded-xl overflow-hidden">
        <div class="bg-orange-50 px-4 py-3 border-b border-orange-200">
          <h4 class="font-semibold text-orange-800 flex items-center gap-2">
            Recherche par Mots-clés
          </h4>
          <p class="text-xs text-orange-600 mt-1">
            Correspondance exacte des termes
          </p>
        </div>
        <div class="p-4 max-h-96 overflow-y-auto">
          <div v-if="keywordResults.length === 0" class="text-center py-8">
            <div class="text-4xl mb-2"></div>
            <p class="text-slate-500 text-sm">
              Aucun résultat trouvé !<br />
              <span class="text-xs">Les mots exacts n'apparaissent pas dans les documents.</span>
            </p>
          </div>
          <div v-else class="space-y-3">
            <div
              v-for="(result, index) in keywordResults"
              :key="result.id"
              @click="openDocument(result, index, 'keyword')"
              class="p-3 bg-orange-50 rounded-lg cursor-pointer hover:bg-orange-100 transition-colors"
            >
              <div class="flex items-center justify-between mb-1">
                <span class="text-xs text-orange-600 font-medium">#{{ index + 1 }}</span>
                <span class="text-xs bg-orange-200 px-2 py-0.5 rounded-full">
                  {{ result.matches }}/{{ result.total_terms || searchQuery.split(" ").length }} termes
                </span>
              </div>
              <h5 class="font-medium text-slate-800 text-sm">Résultat {{ index + 1 }}</h5>
              <p
                class="text-xs text-slate-600 mt-1 line-clamp-2"
                v-html="highlightTerms(getSnippet(result.content), searchQuery)"
              ></p>
            </div>
          </div>
        </div>
      </div>

      <!-- Semantic Search Results -->
      <div class="border border-purple-200 rounded-xl overflow-hidden">
        <div class="bg-purple-50 px-4 py-3 border-b border-purple-200">
          <h4 class="font-semibold text-purple-800 flex items-center gap-2">
            Recherche Sémantique
          </h4>
          <p class="text-xs text-purple-600 mt-1">
            Compréhension du sens et du contexte
          </p>
        </div>
        <div class="p-4 max-h-96 overflow-y-auto">
          <div v-if="semanticResults.length === 0" class="text-center py-8">
            <div class="text-4xl mb-2"></div>
            <p class="text-slate-500 text-sm">Aucun résultat</p>
          </div>
          <div v-else class="space-y-3">
            <div
              v-for="(result, index) in semanticResults"
              :key="result.id"
              @click="openDocument(result, index, 'semantic')"
              class="p-3 bg-purple-50 rounded-lg cursor-pointer hover:bg-purple-100 transition-colors"
            >
              <div class="flex items-center justify-between mb-1">
                <span class="text-xs text-purple-600 font-medium">#{{ index + 1 }}</span>
                <span class="text-xs bg-purple-200 px-2 py-0.5 rounded-full">
                  {{ (result.score * 100).toFixed(0) }}% similarité
                </span>
              </div>
              <h5 class="font-medium text-slate-800 text-sm">Résultat {{ index + 1 }}</h5>
              <p class="text-xs text-slate-600 mt-1 line-clamp-2">
                {{ getSnippet(result.content) }}
              </p>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- Explanation -->
    <div v-if="hasSearched && keywordResults.length === 0 && semanticResults.length > 0" 
         class="mt-4 p-4 bg-gradient-to-r from-green-50 to-emerald-50 rounded-xl border border-green-200">
      <h4 class="font-semibold text-green-800 mb-2">L'IA comprend le sens !</h4>
      <p class="text-sm text-green-700">
        La recherche par mots-clés n'a rien trouvé car les mots exacts 
        "<strong>{{ searchQuery }}</strong>" n'apparaissent pas dans les documents. 
        Mais la recherche sémantique trouve des résultats pertinents car elle comprend 
        le <strong>sens</strong> de votre requête, pas seulement les lettres !
      </p>
    </div>

    <!-- Modal pour afficher le document complet -->
    <div 
      v-if="selectedDoc" 
      class="fixed inset-0 bg-black/50 flex items-center justify-center z-50 p-4"
      @click.self="closeDocument"
    >
      <div class="bg-white rounded-2xl max-w-3xl w-full max-h-[80vh] flex flex-col shadow-2xl">
        <!-- Header de la modale -->
        <div class="p-6 border-b border-slate-200 bg-gradient-to-r from-slate-50 to-white rounded-t-2xl">
          <div class="flex items-start justify-between">
            <div>
              <div class="flex items-center gap-2 mb-2">
                <div class="flex items-center gap-1.5 bg-gradient-to-r from-blue-50 to-purple-50 px-3 py-1 rounded-full">
                  <div class="w-2 h-2 bg-gradient-to-r from-blue-500 to-purple-500 rounded-full"></div>
                  <span class="text-xs font-semibold text-slate-700">
                    {{ selectedDocType === 'semantic' ? `${(selectedDoc.score * 100).toFixed(0)}% similarité` : `${selectedDoc.matches} termes trouvés` }}
                  </span>
                </div>
              </div>
              <h2 class="text-xl font-bold text-slate-900">Résultat {{ selectedDocIndex + 1 }}</h2>
            </div>
            <button
              @click="closeDocument"
              class="p-2 hover:bg-slate-100 rounded-lg transition-colors text-slate-500 hover:text-slate-700"
              title="Fermer"
            >
              <svg xmlns="http://www.w3.org/2000/svg" class="h-6 w-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                <path stroke-linecap="round" stroke-linejoin="round" stroke-width="2" d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
          </div>
          <div class="flex flex-wrap gap-3 text-xs text-slate-600 mt-3">
            <div class="flex items-center gap-1.5 bg-slate-100 px-2 py-1 rounded-lg">
              <span>{{ selectedDoc.content?.length || 0 }} caractères</span>
            </div>
          </div>
        </div>

        <!-- Contenu scrollable -->
        <div class="flex-1 overflow-y-auto p-6">
          <div class="prose prose-slate max-w-none">
            <div class="text-slate-700 leading-relaxed whitespace-pre-wrap">
              {{ selectedDoc.content }}
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>
