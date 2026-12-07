# [TODO.md](http://TODO.md)

*Master thesis data analysis to do list*

### Todo 📋

- [ ] Vérification of other_freq + renaming of overheard
- [ ] In the README upadate the usage part
- [ ] Correct and verify spelling
- [ ] Reverify voc intersection
- [ ] Filtrer age + transcript trop court
- [ ] Regression entre HDD et Age (dot plot)
- [ ] Mixed models
- [ ] Variable interaction
- [ ] Model comparaison
- [ ] Random-forest

### In Progress 🔄

- [ ] Annotation golden corpus pour POS des noms
- [ ] Add the name of file in last dataframe
- [ ] Change the save scheme to a folder by date + fix log save
- [ ] Refactoring of preprocess_raw_chat_line

### Done ✅

- [x] Treat special marker individually in .cha preprocess 07/12/2026

- [x] Stanza + contexte 01/12/2026

- [x] Julian calendar date calculation 26/11/2026

- [x] Stanza + prétraitement 26/11/2026

- [x] Double annotation des POS avec Spacy # (testé) 19/11/2026

- [x] Replace Parser with rustling parser # (testé)  19/11/2026

- [x]  Add corpus filtering in the main script 08/11/2026
  
- [x]  Mixed models first implementation 28/10/2026
  
- [x]  Regular expression for CHAT lemma to convert composed word like 'lave_vaiselle' or 'chauve-souris' 28/10/2026
  
- [x]  Filter noun in lex3 to keep higest freqency POS version 28/10/2026
  
- [x]  Verify french -> english 21/11/2025
  
- [x]  Describe functions 21/11/2025
  
- [x]  Verify age-day conversion 21/11/2025
  
- [x]  Add runtime to log 21/11/2025
  
- [x]  Add terminal print to log or param to log 21/11/2025
  
- [x]  Change name of participant from #numid to name + corpusa 21/11/2025
  
- [x]  Make the custum_panda_saver be interactive and option to backup, overrite or cancel 21/10/2025
  
- [x]  Verify the tokenization parsing -> especially the word repetition (Notting to do since I use the chat tokenisation now) 21/10/2025
  
- [x]  Repair the last line not parsed + refactor the 2 parsing function 21/10/2025
  
- [x]  Make both dictionnary in same format (nb of word or nb of word/million) 08/10/2025
  
- [x]  Simplify main script for easy usage and easy path change 08/10/2025
  
- ❌ Remove POS in final output french_corpa_annotated 08/10/2025
  
- [x]  Save .tsv as .csv (since using csv viewer) 04/10/2025
  
- [x]  Annotate remaining variable 04/10/2025
  
  - [x] Setup an individual id by participant 01/10/2025
  - [x] Calculate mlu by child by transcript 01/10/2025
  - [x] (P1) Calculate lexical diversity (LD) by child \* transcript 04/10/2025
  - [x] (P2) Annotate for each word corresponding LD 04/10/2025
- [x]  Refine the README file 22/09/2025
  
  - [x] Data + repo structure (explain the column in tsv) 22/09/2025
  - [x] Setup + usage + output 22/09/2025
  - ❌ (*Optional*) Contact + Result + Future work
- [x]  Refactor in one main script 09/09/2025
  
- [x]  Put data and result in separate folders 09/09/2025
  
- [x]  Create a README file 09/09/2025
  
- [x]  Create a TODO file 09/09/2025