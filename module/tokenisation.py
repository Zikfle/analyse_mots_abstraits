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
import stanza
from stanza.models.common.doc import Document
stanza.download('fr')

# ---------------------------------------------------------
# Fonctions
# ---------------------------------------------------------

def tokenize_chat(morpho):
    '''
    Extracting morpho decomposition given by CLAN analysis
    of one %mor of an utterance

    Parameters
    ----------
    A raw %mor line as a string

    Returns
    -------
    tree list : 1- a list of lemma, 2- a list of POS
    and 3- a list of morphological flexion
    '''
    list_grapheme2 = morpho.split(' ')
    lemma_sent = []
    pos_sent = []
    flex_sent = []
    for grapheme in list_grapheme2:
        list_token = grapheme.split('$')
        for token_pos in list_token:
            flexion = 'X'
            token_pos = token_pos.split('|')
            if len(token_pos) > 1:
                pos = token_pos[0]
                token_flexion = token_pos[1]
                token_flexion = re.split(r'[&-]', token_flexion, maxsplit=1)
                if len(token_flexion) > 1:
                    flexion = token_flexion[1]
                    token = token_flexion[0]
                else:
                    flexion = 'X'
                    token = token_flexion[0]
                
            else:
                pos = 'X'
                token = token_pos[0]
            lemma_sent.append(token)
            pos_sent.append(pos)
            flex_sent.append(flexion)

    return [lemma_sent,pos_sent,flex_sent]



def get_tokenisation(data_path: str):
    '''
    Take a Dataframe containing .cha transcription line,
    make tree new columns in that Dataframe (lemma, pos, flexion)
    from the %mor column.

    Parameters
    ----------
    A Dataframe of .cha transcription lines

    Returns
    -------
    A Dataframa with tree added column
    '''
    print('---------------------------------------------------------')
    print(f'Reading the DataFrame form {data_path}')
    print('---------------------------------------------------------')
    #import the main corpus datafile
    df = pd.read_csv(data_path, sep = ',', encoding='utf-8')
    #df.index.name = 'id'
    #print(df.columns)

    #all_corpus = ['Champaud' 'Geneva' 'GoadRose' 'Hammelrath' 'Hunkeler' 'Leveille' 'Lyon'
    # 'Palasis' 'Paris' 'StanfordFrench' 'VionColas' 'Yamaguchi' 'York']
    # copus removed : 'GoadRose' #pas de LAE + QC, 'Hammelrath' #story board, 'StanfordFrench' #pas de transcription, 'VionColas' # story
    corpus_to_keep = ['Champaud', 'Geneva', 'GoadRose', 'Hammelrath', 'Leveille', 'Lyon',
                 'Palasis', 'Paris', 'StanfordFrench', 'VionColas', 'Yamaguchi', 'York']

    mask = df['corpus'].isin(corpus_to_keep)
    df = df[mask]
    #filter 2 corpus out of the data
    df = df.loc[df['corpus'] != ('GoadRose')] #pas de LAE + QC
    df = df.loc[df['corpus'] != ('Hammelrath')] #story board
    df = df.loc[df['corpus'] != ('StanfordFrench')] #pas de transcription
    df = df.loc[df['corpus'] != ('VionColas')] # story

    #print(df)

    print('---------------------------------------------------------')
    print('Getting the tokenisation from CLAN mor analysis')
    print('---------------------------------------------------------')

    ids,lemsents,possents,flexions,n_tokens,stan_toks,stan_lems, stan_poss = [],[],[],[],[],[],[],[]
    for index, row in tqdm(df.iloc[:].iterrows(),total=df.shape[0]):
        id = row['id']
        morpho = str(row['mor'])
        uter = str(row['utterance'])
        tokenized = tokenize_chat(morpho)
        ids.append(id)
        lemsents.append(tokenized[0])
        possents.append(tokenized[1])
        flexions.append(tokenized[2])
        n_tokens.append(len(tokenized[0])-1)


    print('---------------------------------------------------------')
    print('Getting the tok, lem and pos from Stanza analysis')
    print('---------------------------------------------------------')
    
    stan_toks,stan_lems, stan_poss = [],[],[]
    nlpstanza = stanza.Pipeline(lang="fr", processors="tokenize,mwt,pos,lemma",tokenize_no_ssplit=True)
    for index, row in tqdm(df.iloc[:].iterrows(),total=df.shape[0]):
        uter = str(row['clean_uter'])
        stan_sents = nlpstanza(uter)
        stan_tok = [word.text for word in stan_sents.sentences[0].words]
        stan_lem = [word.lemma for word in stan_sents.sentences[0].words]
        stan_pos = [word.upos for word in stan_sents.sentences[0].words]

        stan_toks.append(stan_tok)
        stan_lems.append(stan_lem)
        stan_poss.append(stan_pos)



    print('---------------------------------------------------------')
    print('Merging result')
    print('---------------------------------------------------------')

    # putting the generated list in one dictionnary
    ''' for CLAN + Stan
    df_final = {'id': ids, 'lemme': lemsents, 
                'POS': possents, 'flexions' : flexions , 'n_token': n_tokens, 'Stan_tok' : stan_toks , 'Stan_lem' : stan_lems , 'Stan_pos' : stan_poss}
    '''
    # for only stan
    df_final = {'id': ids, 'lemme': stan_lems, 
                'POS': stan_poss, 'flexions' : flexions , 'n_token': n_tokens, 'Stan_tok' : stan_toks}
    #'syllable': sylsents, 'nb_syllable': n_sylsents,

    dataresult = pd.DataFrame(df_final) # putting the dictionnary into a Datafile
    print('Nb of line in innital data :', len(df))
    print('Nb of line in final data :', len(dataresult))


    datafinal = pd.merge(df, dataresult, on="id") #merging the initial data and the result data
    del datafinal['id']
    datafinal.index.name = 'id'
    print(datafinal)
    
    return datafinal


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
    datafinal = get_tokenisation(parsed_path)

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
