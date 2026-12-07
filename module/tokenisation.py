# -*- coding: utf-8 -*-
# ---------------------------------------------------------
# Author: Félix Thibaud
# Created on: 2025-01-28
# Description: Annotation automatique des données du corpus French Corpa CHILDES
# MIT License
# ---------------------------------------------------------

### Importing standard library
import os
#import re
#import pickle
#import json 
from tqdm import tqdm
import pandas as pd
import regex as re

import gc
import torch

# Ensure the GPU is working
cuda_available = torch.cuda.is_available()
print('Torch Version : ', torch.version.cuda)
if cuda_available:
    print(f"CUDA is available! You have {torch.cuda.device_count()} GPU(s) detected.")
    print(f"Using GPU: {torch.cuda.get_device_name(0)}")

else:
    print("CUDA is not available. Ending the script...")
    exit()

DEVICE = "cuda" if torch.cuda.is_available() else "cpu"
import spacy
torch.cuda.set_per_process_memory_fraction(0.95, device=0) #for limiting the memory allocation

# setting up spacy
spacy.require_gpu()
nlp = spacy.load("fr_dep_news_trf", exclude=["parser"]) # importing spacy model: french_transformer
config = {"punct_chars": ['\n']} # definig a hard sentence separator for spacy as '\n'
nlp.add_pipe("sentencizer", config=config)
config2 = {"attrs": {"tensor": None}} # forcing spacy to clear memory at each iteration
nlp.add_pipe("doc_cleaner", config=config2)

# setting up stanza
import stanza
from stanza.models.common.doc import Document
stanza.download('fr')

# ---------------------------------------------------------
# Fonctions: CLAN Parsing
# ---------------------------------------------------------

def tokenize_chat(morpho):
    '''
    Extracting morpho decomposition given by CLAN analysis
    of one %mor of an utterance.
    Returns:
    - CLAN_lem: List of lemmas
    - CLAN_pos: List of POS tags
    '''
    list_grapheme2 = morpho.split(' ')
    lemma_sent = []
    pos_sent = []
    
    for grapheme in list_grapheme2:
        list_token = grapheme.split('$')
        for token_pos in list_token:
            token_pos = token_pos.split('|')
            if len(token_pos) > 1:
                pos = token_pos[0]
                lemma = token_pos[1].split('&')[0] # Extract lemma before flexion
            else:
                pos = 'X'
                lemma = token_pos[0]
            
            lemma_sent.append(lemma)
            pos_sent.append(pos)

    return [lemma_sent, pos_sent]

def process_clan(df):
    '''
    Processes the 'mor' column using CLAN tokenization with a tqdm loop.
    Returns a DataFrame with CLAN_lem, CLAN_pos indexed by 'id'.
    '''
    print('---------------------------------------------------------')
    print('Getting the tokenisation from CLAN mor analysis')
    print('---------------------------------------------------------')
    
    # 1. Force string conversion and handle NaN
    df['mor'] = df['mor'].astype(str).replace('nan', '')
    
    results_map = {}
    
    # 2. Loop with tqdm
    for index, row in tqdm(df.iterrows(), total=len(df)):
        id_val = row['id']
        morpho = row['mor']
        tokenized = tokenize_chat(morpho)
        
        results_map[id_val] = {
            'CLAN_lem': tokenized[0],
            'CLAN_pos': tokenized[1]
        }
        
    # 3. Return as DataFrame
    clan_df = pd.DataFrame.from_dict(results_map, orient='index').reset_index()
    clan_df.rename(columns={'index': 'id'}, inplace=True)
    return clan_df

# ---------------------------------------------------------
# Fonctions: Stanza Parsing
# ---------------------------------------------------------

def process_stanza(df):
    """Process utterances using Stanza NLP pipeline."""
    
    # Initialize Stanza pipeline once outside the loop for efficiency
    nlpstanza = stanza.Pipeline(
        lang="fr", 
        processors="tokenize,mwt,pos,lemma", 
        tokenize_no_ssplit=True
    )
    
    stan_toks, stan_lems, stan_poss, n_tokens = [], [], [], []
    
    # Process each row in the dataframe
    for _, row in tqdm(df.iterrows(), total=len(df)):
        utterance = str(row['clean_uter'])
        
        # Run Stanza on the utterance
        doc = nlpstanza(utterance)
        if doc.sentences:
            words = doc.sentences[0].words
            
            # Extract token, lemma, and POS tags
            stan_tok = [word.text for word in words]
            stan_lem = [word.lemma for word in words]
            stan_pos = [word.upos for word in words]
            
            # Count tokens
            n_token = len(words)
            
            # Append to lists
            stan_toks.append(stan_tok)
            stan_lems.append(stan_lem)
            stan_poss.append(stan_pos)
            n_tokens.append(n_token)
        else:
            stan_toks.append([None])
            stan_lems.append([None])
            stan_poss.append([None])
            n_tokens.append([0])

    
    # Create DataFrame with correct column order
    datastan = pd.DataFrame({
        'STAN_tok': stan_toks, 
        'STAN_lem': stan_lems, 
        'STAN_pos': stan_poss,
        'STAN_ntoken': n_tokens
    })
    
    # Add original index as integer id
    datastan['id'] = df.index.astype(int)
    
    return datastan

def process_stanza_block(df):
    print('---------------------------------------------------------')
    print('Getting the tok, lem and pos from Stanza analysis')
    print('---------------------------------------------------------')

    LINE_CONTEXT = 4
    custom_char = '§'
    transcriptions = {}
    grouped_data = list(df.groupby('transcript_id'))

    for tran_id, group in tqdm(grouped_data, total=len(grouped_data), desc='building context'):
        all_lines = []
        for idx, row in group.iterrows():
            start = max(0, idx - LINE_CONTEXT)
            context_lines = ""
            for context_participant, context_line in zip(
                group['participant_name'][start:idx + 1],
                group['clean_uter'][start:idx],
            ):
                context_lines += f"{context_participant} : {context_line}"
            context_lines += f"{row['participant_name']} :{custom_char} {row['clean_uter']}"
            all_lines.append(context_lines)
        transcriptions[tran_id] = (group['id'].tolist(), all_lines)

    nlpstanza = stanza.Pipeline(
        lang="fr", processors="tokenize,mwt,pos,lemma",
        device=DEVICE, tokenize_no_ssplit=True)
    results_map = {}
    
    for transcript in tqdm(transcriptions.keys(), desc='transcripts'):
        ids, all_lines = transcriptions[transcript]
        for id, line_and_context in tqdm(zip(ids, all_lines), total=len(ids), desc='lines', position=1, leave=False):
            if id not in results_map:
                results_map[id] = {'STAN_tok': [], 'STAN_lem': [], 'STAN_pos': [], 'STAN_ntoken': 0}

            doc = nlpstanza(line_and_context)
            save_word = False

            if not doc.sentences:
                results_map[id]['STAN_tok'] = [None]
                results_map[id]['STAN_lem'] = [None]
                results_map[id]['STAN_pos'] = [None]
                results_map[id]['STAN_ntoken'] = 0
            else:
                for sentence in doc.sentences:
                    for word in sentence.words:
                        if word.text == custom_char:
                            save_word = True
                            continue
                        if save_word:
                            results_map[id]['STAN_tok'].append(word.text)
                            results_map[id]['STAN_lem'].append(word.lemma)
                            results_map[id]['STAN_pos'].append(word.upos)
                results_map[id]['STAN_ntoken'] = len(results_map[id]['STAN_tok'])

    # ── merge back ──────────────────────────────────────────────
    rows = [
        {'id': rid,
         'STAN_tok': v['STAN_tok'],
         'STAN_lem': v['STAN_lem'],
         'STAN_pos': v['STAN_pos'],
         'STAN_ntoken': v['STAN_ntoken']}
        for rid, v in results_map.items()
    ]
    datastan = pd.DataFrame(rows)
    return datastan

# ---------------------------------------------------------
# Fonctions: SpaCy process
# ---------------------------------------------------------

def process_spacy(df):
    """Process utterances using Spacy NLP pipeline."""
    
    stan_toks, stan_lems, stan_poss, n_tokens = [], [], [], []
    
    # Process each row in the dataframe
    for _, row in tqdm(df.iterrows(), total=len(df)):
        utterance = str(row['clean_uter'])
        
        # Run Spacy on the utterance
        doc = nlp(utterance)
        tokens = [token.text for token in doc]
        lemmas = [token.lemma_ for token in doc]
        pos_tags = [token.pos_ for token in doc]
        
        # Count tokens
        #n_token = len(tokens)
        
        # Append to lists
        stan_toks.append(tokens)
        stan_lems.append(lemmas)
        stan_poss.append(pos_tags)
        #n_tokens.append(n_token)
    
    # Create DataFrame with correct column order
    dataspa = pd.DataFrame({
        'SPA_tok': stan_toks, 
        'SPA_lem': stan_lems, 
        'SPA_pos': stan_poss,
        #'STAN_ntoken': n_tokens
    })
    
    # Add original index as integer id
    dataspa['id'] = df.index.astype(int)
    
    return dataspa

def process_spacy_block(df):
    print('---------------------------------------------------------')
    print('Getting the tok, lem and pos from Spacy analysis')
    print('---------------------------------------------------------')

    MAX_CHUNK = 400
    transcriptions = {}
    chunk_ids_map = {}
    grouped_data = list(df.groupby('transcript_id'))

    for tran_id, group in tqdm(grouped_data, total=len(grouped_data)):
        lines = [
            f"{row['participant_name']}\n{row['clean_uter']}"
            for _, row in group.iterrows()
        ]
        ids = group['id'].tolist()

        chunks = []
        start = 0
        for i in range(1, len(lines) + 1):
            if i == len(lines) or len(lines[start:i]) > MAX_CHUNK:
                chunks.append((start, i, "".join(lines[start:i]), ids[start:i]))
                start = i

        for chunk_idx, (s, e, text_block, chunk_ids) in enumerate(chunks, 1):
            key = f"{tran_id}_{chunk_idx}"
            transcriptions[key] = text_block
            chunk_ids_map[key] = chunk_ids

    results_map = {}

    for name_tran in tqdm(transcriptions.keys()):
        text_block = transcriptions[name_tran]
        current_ids = chunk_ids_map[name_tran]
        
        # Each original line becomes 2 Spacy sentences:
        #  - even index: participant_name (header)
        #  - odd index:  utterance
        doc = nlp(text_block)

        # Use parity: odd-indexed sentences are the utterances
        for i, sent in enumerate(doc.sents):
            if i % 2 == 0:
                continue  # skip header sentence

            real_id = i // 2
            if real_id >= len(current_ids):
                continue  # defensive guard

            if not list(sent):
                results_map[current_ids[real_id]] = {
                    'SPA_tok': [None],
                    'SPA_lem': [None],
                    'SPA_pos': [None]
                }
            else:
                results_map[current_ids[real_id]] = {
                    'SPA_tok': [w.text for w in sent],
                    'SPA_lem': [w.lemma_ for w in sent],
                    'SPA_pos': [w.pos_ for w in sent]
                }

        del doc
        gc.collect()

    dataspa = pd.DataFrame.from_dict(results_map, orient='index').reset_index()
    dataspa.rename(columns={'index': 'id'}, inplace=True)
    dataspa['id'] = dataspa['id'].astype(int)
    return dataspa

# ---------------------------------------------------------
# Main Pipeline
# ---------------------------------------------------------

def get_tokenisation(data_path: str, use_clan=True, use_stanza=True, use_spacy=True):
    '''
    Main pipeline function to tokenize, lemmatize, and POS tag a CHILDES corpus dataset.
    
    This function reads a CSV file containing .cha transcription lines, filters it to 
    keep only specific corpora, and then performs NLP analysis using Stanza. 
    It concatenates utterances into transcript blocks, processes them, and maps the 
    results back to the original DataFrame based on the 'id' column.
    
    Parameters
    ----------
    data_path : str
        The file path to the input CSV file containing the parsed transcription data.
        
    Returns
    -------
    pd.DataFrame
        A DataFrame containing the original filtered data plus new columns for 
        Stanza tokens ('Stan_tok'), lemmas ('Stan_lem'), and POS tags ('Stan_pos').
    '''
    print('---------------------------------------------------------')
    print(f'Reading the DataFrame from {data_path}')
    print('---------------------------------------------------------')
    
    df = pd.read_csv(data_path, sep=',', encoding='utf-8')
    #df = df[:1000]
    
    corpus_to_keep = ['Champaud', 'Geneva', 'GoadRose', 'Hammelrath', 'Leveille', 'Lyon',
                       'Palasis', 'Paris', 'StanfordFrench', 'VionColas', 'Yamaguchi', 'York']
    df = df[df['corpus'].isin(corpus_to_keep)] # Filtering logic

    # 1. CLAN
    if use_clan:
        clan_df = process_clan(df)
        df = pd.merge(df, clan_df, on='id', how='left')
        
    # 2. Stanza
    if use_stanza:
        datastan = process_stanza_block(df)
        df = df.merge(datastan, on='id', how='left')
    print(df)
    print(df.columns)
    # 3. Spacy
    if use_spacy:
        dataspa = process_spacy(df)
        df = df.merge(dataspa, on='id', how='left')
        
    # Cleanup
    if 'id' in df.columns:
        df = df.drop(columns=['id'])
    df.index.name = 'id'
    
    print(df)
    print(df.columns)
    return df


# ---------------------------------------------------------
# param
# ---------------------------------------------------------

run_as_test = False
saving = False
save_name = 'french_corpa_token_test.csv'

# run main function
if run_as_test == True:
    current_dir = os.getcwd()
    doc_path = os.path.dirname(current_dir)
    parsed_file_name = 'french_corpa_parsed_stan.csv'
    tokenized_file_name = 'french_corpa_token_stan.csv'
    annotated_file_name = 'french_corpa_annotated_stan.csv'
    child_dico_name = 'child_dico_stan.csv'
    over_dico_name = 'over_dico_stan.csv'

    data_folder_location = os.path.join(doc_path,'data')
    result_folder_location = os.path.join(doc_path,'results')

    parsed_path = os.path.join(doc_path,'results',parsed_file_name)
    datafinal = get_tokenisation(parsed_path,use_spacy=True,use_clan=True,use_stanza=True)

    if saving == True:
        print('---------------------------------------------------------')
        print('Saving the result in a csv file')
        print('---------------------------------------------------------')

        #saving the result
        out_file = os.path.join(result_folder_location, save_name)
        if os.path.exists(out_file):
            #  Ask the user if we should overwrite it
            answer = input(f"File '{out_file}' already exists. Overwrite? (y/n): ").strip().lower()
            if not answer.startswith('y'):
                print("Skipping save – user declined to overwrite.")
                # Optionally exit or simply skip the save step
                # sys.exit(0)   # if you really want to abort the script
            else:
                # User consented – proceed with overwrite
                datafinal.to_csv(out_file, sep=',', encoding='utf-8')
                print('---------------------------------------------------------')
                print('Saving successful')
                print('---------------------------------------------------------')
        else:
            datafinal.to_csv(out_file, sep=',', encoding='utf-8')

            print('---------------------------------------------------------')
            print('Saving successful')
            print('---------------------------------------------------------')
    
    else:
        print('---------------------------------------------------------')
        print('Saving set to false')
        print('---------------------------------------------------------')
