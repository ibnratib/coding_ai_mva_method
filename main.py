"""
AI Builder pour Django - Version améliorée
Génère et modifie du code Django en suivant votre méthodologie exacte
"""

import os
import re
import json
import yaml
from pathlib import Path
from typing import Dict, List, Any, Optional
from dataclasses import dataclass, asdict
import difflib

# ================================================================
# CONFIGURATION
# ================================================================


from openai import OpenAI
client = OpenAI(api_key=api_key)


@dataclass
class CodeSection:
    """Représente une section de code dans views.py"""
    name: str
    start_marker: str
    content: str = ""

@dataclass
class FileChange:
    """Track les changements apportés aux fichiers"""
    file_path: str
    action: str  # 'create', 'update', 'delete'
    old_content: str
    new_content: str
    section: Optional[str] = None

# ================================================================
# 1. HELPERS AMÉLIORÉS
# ================================================================

class CodeAnalyzer:
    """Analyse et manipule le code Django selon votre méthode"""
    
    VIEWS_SECTIONS = [
        "# ================================================================\n# 1. IMPORTS\n# ================================================================",
        "# ================================================================\n# 2. VUES PRINCIPALES (pages HTML)\n# ================================================================",
        "# ================================================================\n# 3. AJAX CALLS (lecture, rendu partiel, suppression)\n# ================================================================",
        "# ================================================================\n# 4. AJAX FORMS (soumission de formulaires)\n# ================================================================"
    ]
    
    @staticmethod
    def parse_views_file(content: str) -> Dict[str, str]:
        """Parse views.py en sections selon votre structure"""
        sections = {
            "imports": "",
            "vues_principales": "",
            "ajax_calls": "",
            "ajax_forms": ""
        }
        
        # Pattern plus flexible pour détecter les sections
        patterns = {
            "imports": r"# ={60,}\s*#\s*1\.\s*IMPORTS\s*#\s*={60,}(.*?)(?=# ={60,}|$)",
            "vues_principales": r"# ={60,}\s*#\s*2\.\s*VUES PRINCIPALES.*?#\s*={60,}(.*?)(?=# ={60,}|$)",
            "ajax_calls": r"# ={60,}\s*#\s*3\.\s*AJAX CALLS.*?#\s*={60,}(.*?)(?=# ={60,}|$)",
            "ajax_forms": r"# ={60,}\s*#\s*4\.\s*AJAX FORMS.*?#\s*={60,}(.*?)(?=# ={60,}|$)"
        }
        
        for section_name, pattern in patterns.items():
            match = re.search(pattern, content, re.DOTALL | re.IGNORECASE)
            if match:
                sections[section_name] = match.group(1).strip()
        
        return sections
    
    @staticmethod
    def rebuild_views_file(sections: Dict[str, str]) -> str:
        """Reconstruit views.py avec toutes les sections"""
        template = """# views.py
# ================================================================
# 1. IMPORTS
# ================================================================
{imports}

# ================================================================
# 2. VUES PRINCIPALES (pages HTML)
# ================================================================

{vues_principales}

# ================================================================
# 3. AJAX CALLS (lecture, rendu partiel, suppression)
# ================================================================

{ajax_calls}

# ================================================================
# 4. AJAX FORMS (soumission de formulaires)
# ================================================================

{ajax_forms}
"""
        return template.format(**sections)
    
    @staticmethod
    def extract_function_names(code: str) -> List[str]:
        """Extrait les noms de fonctions d'un code Python"""
        pattern = r"def\s+([a-zA-Z_][a-zA-Z0-9_]*)\s*\("
        return re.findall(pattern, code)
    
    @staticmethod
    def extract_model_names(code: str) -> List[str]:
        """Extrait les noms de modèles Django"""
        pattern = r"class\s+([A-Z][a-zA-Z0-9_]*)\s*\([^)]*Model[^)]*\):"
        return re.findall(pattern, code)

# ================================================================
# 2. AGENTS AI OPTIMISÉS
# ================================================================

class PromptTemplates:
    """Templates de prompts optimisés pour chaque agent"""
    
    ANALYZER = """Tu es un expert Django. Analyse ces instructions et réponds en JSON strict.

INSTRUCTIONS UTILISATEUR:
{instructions}

FEATURES EXISTANTES (features.yaml):
{features_yaml}

STRUCTURE PROJET:
{project_structure}

Ta tâche: Identifier si c'est:
1. Une NOUVELLE fonctionnalité (créer nouveaux fichiers)
2. Une MODIFICATION d'existant (modifier fichiers existants)

MÉTHODE À SUIVRE OBLIGATOIREMENT:
- views.py avec 4 sections: IMPORTS, VUES PRINCIPALES, AJAX CALLS, AJAX FORMS
- AJAX CALLS: @login_required, json.loads(request.body), function dispatcher
- AJAX FORMS: @require_POST, request.POST.get(), form_id dispatcher
- Templates: extends base.html, Bootstrap 5, form-control classes
- JavaScript: jQuery, JSON.stringify, fetch avec headers CSRF
- Noms: snake_case (fonctions/variables), CamelCase (Models), form_id="NomForm"

OUTPUT JSON STRICT (sans markdown):
{{
  "type": "new_feature|modification",
  "feature_name": "nom_snake_case",
  "description": "description claire",
  "impacts": [
    {{
      "file": "chemin/fichier.py",
      "reason": "pourquoi modifier",
      "type": "models|views|urls|template|js"
    }}
  ],
  "new_files": [
    {{
      "path": "chemin/fichier.ext",
      "type": "models|views|urls|template|js",
      "purpose": "raison de création"
    }}
  ]
}}
"""

    GENERATOR = """Tu es un développeur Django expert. Génère du code PRODUCTION-READY, parfaitement structuré et respectant strictement toutes les conventions indiquées.

FEATURE À GÉNÉRER:
{feature_details}

FICHIERS EXISTANTS:
{existing_files}

# ==========================================================
# RÈGLE DE BASE ESSENTIELLE (NOUVEAU) — NAMING SYSTEM
# ==========================================================
Tu dois générer automatiquement tous les noms des classes, IDs HTML, noms des modèles, vues, URLs, formulaires, templates, fichiers JS internes selon cette règle :

NOMMAGE CANONIQUE = "<FEATURE>_<ROLE>"
- FEATURE = slug en snake_case du nom de la fonctionnalité (ex: gestion_categories → categories)
- ROLE = model | form | list | filter | modal | page | table | row | vue | ajax_call | ajax_form | action_button…

| Élément                       | Règle                                              | Exemple (feature = `categories`) |
| ----------------------------- | -------------------------------------------------- | -------------------------------- |
| Fonction AJAX             | feature_ajax_action                                    | `categories_ajax_filter_list`    |
|                           |                                                        | `categories_ajax_modal_add_adit` |
| Action AJAX envoyée du JS | action_feature_role                                    | `filter_categories_list`         |
| ID de filtre HTML         | feature_filter_champ                                   | `categories_filter_nom`          |
| ID bouton ajouter         | btn_feature_add                                        | `btn_categories_add`             |
| ID bouton modifier        | btn_feature_edit                                       | `btn_categories_edit`            |
| ID bouton supprimer       | btn_feature_delete                                     | `btn_categories_delete`          |
| Template page principale  | feature_page.html                                      | `categories_page.html`           |
| Widget liste              | feature_liste.html                                     | `categories_liste.html`          |
| Widget modal              | feature_modal.html                                     | `categories_modal.html`          |
| Variable JS globale (id)  | feature_obj_id                                         | `categories_obj_id`              |
| Nom du formulaire HTML    | FeatureForm (Django Form) et id="feature_form"         | `id="categories_form"`           |



Toujours appliquer cette règle partout dans le code (models, views, templates, widgets, JS, classes CSS, IDs HTML…).

# ==========================================================
# RÈGLE DYNAMIQUE (NOUVEAU)
# ==========================================================
Le code généré doit :
- ajouter automatiquement les actions nécessaires selon le contenu des widgets (modifier, supprimer, dupliquer…)
- ajouter automatiquement les fonctions JS cohérentes (ex: btn_categories_delete → fonction categories_ajax_delete)
- ajouter automatiquement les appels AJAX manquants
- adapter la structure du HTML si la fonctionnalité contient des colonnes supplémentaires ou des filtres
- générer la logique côté backend en fonction des actions détectées

Tu dois compléter intelligemment :
- la page principale
- les scripts JS
- les widgets liste
- les widgets modal
- les sections views (principal, ajax calls, ajax forms)

# ==========================================================
# STRUCTURE À PRODUIRE
# ==========================================================

1. MODELS.PY:
(code du modèle complet basé sur le naming system)

2. VIEWS.PY (3 sections séparées)

"imports": "tous les imports nécessaires",
"vues_principales": "vues Django",
"ajax_calls": "switch des appels AJAX, tri, filtres, action modal…",
"ajax_forms": "gestion des formulaires CRUD complet"


3. URLS.PY:
urlpatterns complets basés sur le naming system

4. TEMPLATE PAGE PRINCIPALE:
- IDs et class dynamiques (naming system)
- actions dynamiques selon les widgets
- JS complet : filtres, ouverture modal, soumission formulaire, suppression, pagination…

5. WIDGET LISTE:
- colonnes dynamiques
- boutons actions dynamiques
- classes et IDs cohérents

6. MODAL FORM:
- champs dynamiques
- IDs respectant les conventions

** Attention : utilise les documents disponibles dans le vector store pour fournir qui fournissent des exemples concrets de code Django respectant ces conventions. **

# ==========================================================
# FORMAT DE SORTIE STRICT
# ==========================================================
OUTPUT JSON STRICT (pas de markdown, pas de commentaires) :
{{
  "models_py": "...",
  "views_py": {{
    "imports": "...",
    "vues_principales": "...",
    "ajax_calls": "...",
    "ajax_forms": "..."
  }},
  "urls_py": "...",
  "templates": {{
    "app/feature_page.html": "...",
    "app/widgets/liste.html": "...",
    "app/widgets/modal.html": "..."
  {{
{{

"""

    MODIFIER = """Tu es un expert en refactoring Django. Modifie ce code PRÉCISÉMENT.

FICHIER: {file_path}
SECTION: {section}

CODE ACTUEL:
```
{existing_code}
```

INSTRUCTIONS DE MODIFICATION:
{instructions}

CONTRAINTES:
- Garde la structure existante
- Respecte la méthode (sections, patterns AJAX, etc.)
- Préserve les fonctions non impactées
- Ajoute les imports nécessaires
- Garde la cohérence des noms

OUTPUT: Le code modifié COMPLET de cette section (sans délimiteurs de section, sans markdown)
"""

    VALIDATOR = """Tu es un validateur de code Django strict.

CODE À VALIDER:
```
{code}
```

CRITÈRES DE VALIDATION:
1. Syntaxe Python valide
2. Imports corrects (models, JsonResponse, render_to_string, etc.)
3. Pattern AJAX: JSON.stringify côté JS, json.loads côté Python
4. Décorateurs: @login_required, @require_POST
5. Bootstrap: form-control, btn classes
6. Noms: snake_case (fonctions), CamelCase (Models)
7. CSRF token présent
8. Gestion erreurs avec try/except
9. Messages de retour clairs

OUTPUT JSON STRICT:
{{
  "valid": true/false,
  "errors": ["liste des erreurs trouvées"],
  "warnings": ["avertissements non-bloquants"],
  "suggestions": ["améliorations suggérées"],
  "metadata": {{
    "models": ["NomModel1", "NomModel2"],
    "views": ["nom_vue1", "nom_vue2"],
    "ajax_functions": ["function1", "function2"],
    "forms": ["Form1", "Form2"]
  }}
}}
"""


class AIAgents:
    """Agents AI pour analyser, générer, modifier et valider le code"""
    
    @staticmethod
    def call_openai(prompt: str, model: str = "gpt-4o-mini", temperature: float = 0.2, use_vector: bool = False) -> str:
        """Appel API OpenAI avec retry et error handling"""
        try:
            args = {
                "model": model,
                "instructions": "Tu es un expert Django. Réponds UNIQUEMENT en JSON valide, sans markdown.",
                "input": prompt,
                "temperature": temperature
            }

            # Ajout conditionnel du vector store
            if use_vector:
                args["tools"] = [{
                    "type": "file_search",
                    "vector_store_ids": [vector_file_id]
                }]

            response = client.responses.create(**args)
            return response.output_text.strip()
        except Exception as e:
            print(f"Erreur OpenAI: {e}")
            return "{}"
    
    @staticmethod
    def clean_json_response(response: str) -> str:
        """Nettoie la réponse pour extraire le JSON"""
        # Supprime les markdown code blocks
        response = re.sub(r'```json\s*', '', response)
        response = re.sub(r'```\s*', '', response)
        return response.strip()
    
    @classmethod
    def analyze(cls, instructions: str, features_yaml: str, project_structure: Dict) -> Dict:
        """Agent 1: Analyse les instructions"""
        prompt = PromptTemplates.ANALYZER.format(
            instructions=instructions,
            features_yaml=features_yaml,
            project_structure=json.dumps(project_structure, indent=2)
        )
        
        response = cls.call_openai(prompt, model="gpt-4o-mini")
        cleaned = cls.clean_json_response(response)
        
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError as e:
            print(f"Erreur parsing JSON: {e}")
            print(f"Response: {cleaned}")
            return {"type": "error", "message": str(e)}
    
    @classmethod
    def generate(cls, feature_details: Dict, existing_files: Dict) -> Dict:
        """Agent 2: Génère du nouveau code"""
        prompt = PromptTemplates.GENERATOR.format(
            feature_details=json.dumps(feature_details, indent=2),
            existing_files=json.dumps(existing_files, indent=2)
        )
        
        response = cls.call_openai(prompt, model="gpt-4o-mini", use_vector=True)
        cleaned = cls.clean_json_response(response)
        
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError as e:
            print(f"Erreur parsing JSON: {e}")
            return {}
    
    @classmethod
    def modify(cls, file_path: str, section: str, existing_code: str, instructions: str) -> str:
        """Agent 3: Modifie du code existant"""
        prompt = PromptTemplates.MODIFIER.format(
            file_path=file_path,
            section=section,
            existing_code=existing_code,
            instructions=instructions
        )
        
        return cls.call_openai(prompt, model="gpt-4o-mini")
    
    @classmethod
    def validate(cls, code: str) -> Dict:
        """Agent 4: Valide le code généré"""
        prompt = PromptTemplates.VALIDATOR.format(code=code)
        
        response = cls.call_openai(prompt, model="gpt-4o-mini")
        cleaned = cls.clean_json_response(response)
        
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            return {
                "valid": False,
                "errors": ["Impossible de parser la réponse de validation"],
                "warnings": [],
                "suggestions": [],
                "metadata": {}
            }

# ================================================================
# 3. GESTIONNAIRE DE PROJET
# ================================================================

class ProjectManager:
    """Gère la structure du projet Django"""
    
    def __init__(self, project_path: str):
        self.project_path = Path(project_path)
        self.changes: List[FileChange] = []
    
    def get_structure(self) -> Dict:
        """Retourne la structure du projet"""
        structure = {
            "apps": [],
            "files": {}
        }
        
        # Liste les apps Django
        for item in self.project_path.iterdir():
            if item.is_dir() and (item / "models.py").exists():
                structure["apps"].append(item.name)
                structure["files"][item.name] = {
                    "models": (item / "models.py").exists(),
                    "views": (item / "views.py").exists(),
                    "urls": (item / "urls.py").exists(),
                }
        
        return structure
    
    def read_file(self, file_path: str) -> str:
        """Lit le contenu d'un fichier"""
        full_path = self.project_path / file_path
        if full_path.exists():
            return full_path.read_text(encoding='utf-8')
        return ""
    
    def write_file(self, file_path: str, content: str, backup: bool = True):
        """Écrit dans un fichier avec backup optionnel"""
        full_path = self.project_path / file_path
        
        # Backup si le fichier existe
        if backup and full_path.exists():
            old_content = full_path.read_text(encoding='utf-8')
            self.changes.append(FileChange(
                file_path=file_path,
                action='update',
                old_content=old_content,
                new_content=content
            ))
        
        # Crée les dossiers si nécessaire
        full_path.parent.mkdir(parents=True, exist_ok=True)
        
        # Écrit le contenu
        full_path.write_text(content, encoding='utf-8')
    
    def rollback(self):
        """Annule tous les changements"""
        for change in reversed(self.changes):
            if change.action == 'update':
                full_path = self.project_path / change.file_path
                full_path.write_text(change.old_content, encoding='utf-8')
            elif change.action == 'create':
                full_path = self.project_path / change.file_path
                if full_path.exists():
                    full_path.unlink()
        
        self.changes.clear()
    
    def show_diff(self, file_path: str):
        """Affiche le diff d'un fichier modifié"""
        for change in self.changes:
            if change.file_path == file_path:
                diff = difflib.unified_diff(
                    change.old_content.splitlines(keepends=True),
                    change.new_content.splitlines(keepends=True),
                    fromfile=f"a/{file_path}",
                    tofile=f"b/{file_path}"
                )
                print(''.join(diff))

# ================================================================
# 4. ORCHESTRATEUR PRINCIPAL
# ================================================================

class DjangoAIBuilder:
    """Orchestrateur principal du build AI"""
    
    def __init__(self, project_path: str):
        self.project_manager = ProjectManager(project_path)
        self.analyzer = CodeAnalyzer()
        self.agents = AIAgents()
        self.yaml_path = self.project_manager.project_path / "features.yaml"
    
    def build(self, instructions: str, dry_run: bool = False, interactive: bool = True):
        """
        Point d'entrée principal
        
        Args:
            instructions: Instructions en langage naturel
            dry_run: Si True, affiche les changements sans les appliquer
            interactive: Si True, demande confirmation avant chaque étape
        """
        print("=" * 70)
        print("🤖 Django AI Builder - Démarrage")
        print("=" * 70)
        
        try:
            # Étape 1: Analyse
            print("\n📊 Étape 1/4: Analyse des instructions...")
            analysis = self._analyze_instructions(instructions)
            
            if interactive:
                print(f"\nType: {analysis.get('type')}")
                print(f"Feature: {analysis.get('feature_name')}")
                print(f"Description: {analysis.get('description')}")
                
                if input("\nContinuer? (o/n): ").lower() != 'o':
                    return
            
            # Étape 2: Génération/Modification
            print("\n⚙️  Étape 2/4: Génération du code...")
            generated_code = self._generate_code(analysis)
            
            if dry_run:
                print("\n[DRY RUN] Code généré:")
                print(json.dumps(generated_code, indent=2))
                return
            
            # Étape 3: Validation
            print("\n✅ Étape 3/4: Validation du code...")
            validation = self._validate_code(generated_code)
            
            if not validation['valid']:
                print(f"❌ Erreurs de validation:")
                for error in validation['errors']:
                    print(f"  - {error}")
                
                if not interactive or input("\nContinuer quand même? (o/n): ").lower() != 'o':
                    return
            
            # Étape 4: Intégration
            print("\n💾 Étape 4/4: Intégration du code...")
            self._integrate_code(generated_code, analysis)
            
            # Update features.yaml
            self._update_features_yaml(analysis, validation)
            
            print("\n✅ Build terminé avec succès!")
            print(f"📝 {len(self.project_manager.changes)} fichiers modifiés")
            
            # Affiche les diffs si demandé
            if interactive and input("\nAfficher les diffs? (o/n): ").lower() == 'o':
                for change in self.project_manager.changes:
                    print(f"\n{'=' * 70}")
                    print(f"Fichier: {change.file_path}")
                    print('=' * 70)
                    self.project_manager.show_diff(change.file_path)
        
        except Exception as e:
            print(f"\n❌ Erreur: {e}")
            if not dry_run and input("\nRollback? (o/n): ").lower() == 'o':
                self.project_manager.rollback()
                print("✅ Rollback effectué")
    
    def _analyze_instructions(self, instructions: str) -> Dict:
        """Analyse les instructions avec l'agent"""
        features_yaml = self.project_manager.read_file("features.yaml")
        project_structure = self.project_manager.get_structure()
        
        analysis = self.agents.analyze(instructions, features_yaml, project_structure)
        
        if analysis.get('type') == 'error':
            raise Exception(f"Erreur d'analyse: {analysis.get('message')}")
        
        return analysis
    
    def _generate_code(self, analysis: Dict) -> Dict:
        """Génère le code basé sur l'analyse"""
        # Récupère les fichiers existants pertinents
        existing_files = {}
        
        for impact in analysis.get('impacts', []):
            file_path = impact['file']
            content = self.project_manager.read_file(file_path)
            if content:
                existing_files[file_path] = content
        
        # Génère le nouveau code
        generated = self.agents.generate(analysis, existing_files)
        
        return generated
    
    def _validate_code(self, generated_code: Dict) -> Dict:
        """Valide tout le code généré"""
        all_code = []
        
        # Collecte tout le code à valider
        if 'models_py' in generated_code:
            all_code.append(generated_code['models_py'])
        
        if 'views_py' in generated_code:
            for section, code in generated_code['views_py'].items():
                all_code.append(code)
        
        if 'urls_py' in generated_code:
            all_code.append(generated_code['urls_py'])
        
        # Valide le code combiné
        combined_code = "\n\n".join(all_code)
        validation = self.agents.validate(combined_code)
        
        return validation
    
    def _integrate_code(self, generated_code: Dict, analysis: Dict):
        """Intègre le code généré dans le projet"""
        app_name = analysis.get('feature_name', 'app')
        
        # 1. Intègre models.py
        if 'models_py' in generated_code:
            models_path = f"{app_name}/models.py"
            existing_models = self.project_manager.read_file(models_path)
            
            if existing_models:
                # Append au fichier existant
                new_models = existing_models + "\n\n" + generated_code['models_py']
                self.project_manager.write_file(models_path, new_models)
            else:
                # Crée le fichier avec template
                template = """from django.db import models
                        from core.models import ModelDeBase, Compte

                        """
                self.project_manager.write_file(
                    models_path, 
                    template + generated_code['models_py']
                )
        
        # 2. Intègre views.py
        if 'views_py' in generated_code:
            views_path = f"{app_name}/views.py"
            existing_views = self.project_manager.read_file(views_path)
            
            if existing_views:
                # Parse et merge avec l'existant
                sections = self.analyzer.parse_views_file(existing_views)
                
                for section_name, new_code in generated_code['views_py'].items():
                    if new_code.strip():
                        if sections[section_name]:
                            # Append à la section existante
                            sections[section_name] += "\n\n" + new_code
                        else:
                            # Crée la section
                            sections[section_name] = new_code
                
                # Reconstruit le fichier
                new_views = self.analyzer.rebuild_views_file(sections)
                self.project_manager.write_file(views_path, new_views)
            else:
                # Crée un nouveau fichier views.py
                sections = {
                    "imports": generated_code['views_py'].get('imports', ''),
                    "vues_principales": generated_code['views_py'].get('vues_principales', ''),
                    "ajax_calls": generated_code['views_py'].get('ajax_calls', ''),
                    "ajax_forms": generated_code['views_py'].get('ajax_forms', '')
                }
                new_views = self.analyzer.rebuild_views_file(sections)
                self.project_manager.write_file(views_path, new_views)
        
        # 3. Intègre urls.py
        if 'urls_py' in generated_code:
            urls_path = f"{app_name}/urls.py"
            existing_urls = self.project_manager.read_file(urls_path)
            
            if existing_urls:
                # Append aux patterns existants
                # Recherche la liste urlpatterns
                pattern = r'(urlpatterns\s*=\s*\[)(.*?)(\])'
                match = re.search(pattern, existing_urls, re.DOTALL)
                
                if match:
                    new_patterns = generated_code['urls_py']
                    # Extrait juste les path() du code généré
                    paths = re.findall(r'path\([^)]+\),?', new_patterns)
                    
                    # Insère avant le ]
                    existing_patterns = match.group(2)
                    updated_patterns = existing_patterns.rstrip() + "\n    " + "\n    ".join(paths)
                    
                    new_urls = existing_urls[:match.start(2)] + updated_patterns + existing_urls[match.end(2):]
                    self.project_manager.write_file(urls_path, new_urls)
            else:
                # Crée le fichier
                self.project_manager.write_file(urls_path, generated_code['urls_py'])
        
        # 4. Intègre templates
        if 'templates' in generated_code:
            for template_path, template_content in generated_code['templates'].items():
                full_path = f"{app_name}/templates/{template_path}"
                self.project_manager.write_file(full_path, template_content)
        
        # 5. Intègre static files
        if 'static' in generated_code:
            for static_path, static_content in generated_code['static'].items():
                full_path = f"{app_name}/static/{static_path}"
                self.project_manager.write_file(full_path, static_content)
    
    def _update_features_yaml(self, analysis: Dict, validation: Dict):
        """Met à jour features.yaml avec les nouvelles infos"""
        # Charge le YAML existant
        if self.yaml_path.exists():
            with open(self.yaml_path, 'r', encoding='utf-8') as f:
                data = yaml.safe_load(f) or {'features': []}
        else:
            data = {'features': []}
        
        # Crée l'entrée de feature
        feature_entry = {
            'name': analysis.get('feature_name'),
            'description': analysis.get('description'),
            'type': analysis.get('type'),
            'created_at': str(Path.cwd()),
            'models': validation.get('metadata', {}).get('models', []),
            'views': validation.get('metadata', {}).get('views', []),
            'ajax_functions': validation.get('metadata', {}).get('ajax_functions', []),
            'forms': validation.get('metadata', {}).get('forms', []),
            'files_modified': [change.file_path for change in self.project_manager.changes]
        }
        
        # Ajoute ou met à jour
        existing_idx = None
        for idx, feat in enumerate(data['features']):
            if feat['name'] == feature_entry['name']:
                existing_idx = idx
                break
        
        if existing_idx is not None:
            data['features'][existing_idx] = feature_entry
        else:
            data['features'].append(feature_entry)
        
        # Sauvegarde
        with open(self.yaml_path, 'w', encoding='utf-8') as f:
            yaml.dump(data, f, default_flow_style=False, allow_unicode=True)


# ================================================================
# 5. CLI ET UTILITAIRES
# ================================================================

def create_project_template(project_path: str):
    """Crée la structure de base d'un projet Django"""
    base_path = Path(project_path)
    base_path.mkdir(parents=True, exist_ok=True)
    
    # Crée features.yaml
    features_yaml = base_path / "features.yaml"
    if not features_yaml.exists():
        features_yaml.write_text(yaml.dump({'features': []}, default_flow_style=False))
    
    # Crée l'app de base
    app_path = base_path / "app"
    app_path.mkdir(exist_ok=True)
    
    # models.py
    (app_path / "models.py").write_text("""from django.db import models
from core.models import ModelDeBase, Compte

# Vos modèles ici
""")
    
    # views.py avec structure
    (app_path / "views.py").write_text("""# views.py
# ================================================================
# 1. IMPORTS
# ================================================================
import json
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.template.loader import render_to_string
from django.shortcuts import render
from django.contrib.auth.decorators import login_required

# ================================================================
# 2. VUES PRINCIPALES (pages HTML)
# ================================================================


# ================================================================
# 3. AJAX CALLS (lecture, rendu partiel, suppression)
# ================================================================


# ================================================================
# 4. AJAX FORMS (soumission de formulaires)
# ================================================================

""")
    
    # urls.py
    (app_path / "urls.py").write_text("""from django.urls import path
from . import views

urlpatterns = [
    # Vos URLs ici
]
""")
    
    # Crée dossiers templates et static
    (app_path / "templates" / "app").mkdir(parents=True, exist_ok=True)
    (app_path / "static" / "app").mkdir(parents=True, exist_ok=True)
    
    print(f"✅ Structure de projet créée dans: {project_path}")


def main():
    """Point d'entrée CLI"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description="🤖 Django AI Builder - Génère et modifie du code Django avec l'IA"
    )
    parser.add_argument(
        '--instructions',
        required=True,
        help="Instructions en langage naturel pour la feature à créer/modifier"
    )
    parser.add_argument(
        '--project-path',
        default='.',
        help="Chemin du projet Django (défaut: répertoire courant)"
    )
    parser.add_argument(
        '--dry-run',
        action='store_true',
        help="Affiche les changements sans les appliquer"
    )
    parser.add_argument(
        '--no-interactive',
        action='store_true',
        help="Mode non-interactif (pas de confirmations)"
    )
    parser.add_argument(
        '--init',
        action='store_true',
        help="Initialise la structure de base du projet"
    )
    
    args = parser.parse_args()
    
    # Initialisation si demandée
    if args.init:
        create_project_template(args.project_path)
        return
    
    # Build AI
    builder = DjangoAIBuilder(args.project_path)
    builder.build(
        instructions=args.instructions,
        dry_run=args.dry_run,
        interactive=not args.no_interactive
    )


# ================================================================
# 6. EXEMPLES D'UTILISATION
# ================================================================

if __name__ == "__main__":
    # Exemples d'utilisation
    
    # Exemple 1: Créer une nouvelle feature
    """
    python ai_builder.py --instructions "Créer une gestion de fournisseurs avec nom, téléphone, email, adresse" --project-path "C:/Users/yra/Desktop/priive\AI method MVA\app"
    """
    
    # Exemple 2: Modifier une feature existante
    """
    python ai_builder.py --instructions "Ajouter un champ 'pays' au modèle Fournisseur et l'afficher dans le tableau" --project-path "C:/Users/yra/Desktop/priive\AI method MVA\app"
    """
    
    # Exemple 3: Dry-run pour voir les changements
    """
    python ai_builder.py --instructions "Créer une gestion de catégories" --project-path "C:/Users/yra/Desktop/priive\AI method MVA\app" --dry-run
    """
    
    # Exemple 4: Mode non-interactif (CI/CD)
    """
    python ai_builder.py --instructions "..." --project-path "C:/Users/yra/Desktop/priive\AI method MVA\app" --no-interactive
    """
    
    # Exemple 5: Initialiser un nouveau projet
    """
    python ai_builder.py --init --project-path ./nouveau_projet
    """
    
    main()


# ================================================================
# 7. TESTS UNITAIRES
# ================================================================

def test_code_analyzer():
    """Test du parser de views.py"""
    sample_views = """# views.py
# ================================================================
# 1. IMPORTS
# ================================================================
import json
from django.http import JsonResponse

# ================================================================
# 2. VUES PRINCIPALES (pages HTML)
# ================================================================

def ma_vue(request):
    return render(request, 'template.html')

# ================================================================
# 3. AJAX CALLS (lecture, rendu partiel, suppression)
# ================================================================

def ajax_calls(request):
    pass

# ================================================================
# 4. AJAX FORMS (soumission de formulaires)
# ================================================================

def ajax_forms(request):
    pass
"""
    
    analyzer = CodeAnalyzer()
    sections = analyzer.parse_views_file(sample_views)
    
    assert 'import json' in sections['imports']
    assert 'def ma_vue' in sections['vues_principales']
    assert 'def ajax_calls' in sections['ajax_calls']
    assert 'def ajax_forms' in sections['ajax_forms']
    
    print("✅ Test CodeAnalyzer: OK")


def test_rebuild_views():
    """Test de reconstruction de views.py"""
    analyzer = CodeAnalyzer()
    
    sections = {
        "imports": "import json",
        "vues_principales": "def test(): pass",
        "ajax_calls": "def ajax_calls(): pass",
        "ajax_forms": "def ajax_forms(): pass"
    }
    
    rebuilt = analyzer.rebuild_views_file(sections)
    
    assert '# 1. IMPORTS' in rebuilt
    assert '# 2. VUES PRINCIPALES' in rebuilt
    assert '# 3. AJAX CALLS' in rebuilt
    assert '# 4. AJAX FORMS' in rebuilt
    assert 'import json' in rebuilt
    
    print("✅ Test rebuild_views_file: OK")


def run_tests():
    """Lance tous les tests"""
    print("\n" + "=" * 70)
    print("🧪 Lancement des tests")
    print("=" * 70 + "\n")
    
    test_code_analyzer()
    test_rebuild_views()
    
    print("\n✅ Tous les tests passés!")


# Pour lancer les tests:
# python ai_builder.py --test
# if __name__ == "__main__" and "--test" in __import__('sys').argv:
#     run_tests()
# else:
#     main()
