# -*- coding: utf-8 -*-
# ---------------------------------------------------------
# Author: Félix Thibaud
# Created on: 2025-01-28
# Description: Annotation automatique des données du corpus French Corpa CHILDES
# MIT License
# ---------------------------------------------------------

### Importing strandard library
import os
#import re
#import pickle
#import json 
from tqdm import tqdm
import pandas as pd
import gc #garbage collector

### Importing nlp and deep learning library
import spacy 
import torch

# setting up cuda gpu for spacy
device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
spacy.require_gpu()
torch.cuda.set_per_process_memory_fraction(0.95, device=0) # limiting python gpu memory usage to 90%
nlp = spacy.load("fr_dep_news_trf", exclude=["parser"]) # importing spacy model: french_transformer
config = {"punct_chars": ['\n']} # definig a hard sentence separator for spacy as '\n'
nlp.add_pipe("sentencizer", config=config)
config2 = {"attrs": {"tensor": None}} # forcing spacy to clear memory at each iteration
nlp.add_pipe("doc_cleaner", config=config2)

# ---------------------------------------------------------
# Data management
# ---------------------------------------------------------

#get working path
cur_path = os.path.abspath(os.getcwd())
data_path = os.path.join(cur_path, "data")
module_path = os.path.join(cur_path, "annotation")

#import the main corpus datafile
df = pd.read_csv(os.path.join(data_path, "data_french_corpa.csv"))
#print(df.columns)


#filter 2 corpus out of the data
df = df.loc[df['corpus_name'] != ('French-Lyon')]
df = df.loc[df['corpus_name'] != ('Geneva')]

#create a list of all speaker_name
all_participant = df['speaker_name'].unique()

#filter the data 1-keep pertinant column 2- keep target child 3-
df = df[['id','collection_id','transcript_id','corpus_name','utterance_order','speaker_role','speaker_name','gloss','target_child_age']] # keep only pertinant column
df = df.sort_values(by=['collection_id','transcript_id','utterance_order'], ascending=[True, True, True]) # order the row in the chronological order
#df = df.loc[df['speaker_role'] == ('Target_Child')] # keep only target child

#create list of all child speaker_name
#all_child = df['speaker_name'].unique()


print('---------------------------------------------------------')
print('Concatenating all lines of each transcription in one string')
print('---------------------------------------------------------')

# Dictionnary containing key = id of the transciption, value = the transcript as a unique string
# The lines are concatenated in the form : 'ID role : string1.\nID role : sting2.\n' ex: '186800 Target_child : oui.\n186801 Mother : oui.\n'
transcriptions = {}

for index, row in tqdm(df.iloc[:].iterrows(),total=df.shape[0]): # iterrating over all the line of the dataframe (data_french_corpa)
    uter = str(row['gloss'])
    id = str(row['id'])
    role = str(row['speaker_role'])
    tran = row['transcript_id']
    if tran not in transcriptions:
        newtext = id + ' '  + role + ' : ' + uter + '\n'
        transcriptions[tran] = newtext
    else:
        oldtext = transcriptions[tran]
        newtext = oldtext + id + ' ' + role + ' : ' + uter + '\n'
        transcriptions[tran] = newtext
    if len(transcriptions[tran]) > 1000000: #check if the concatenated transcription is too long for spacy
        print('Erreur 01 : Str too long too be treated in Spcy')
        exit()



print('---------------------------------------------------------')
print('Tokenization, POS tagging and lemmatization')
print('of all sentence with spacy.')
print('---------------------------------------------------------')


ids,tokensents,lemsents,possents,n_tokens = [],[],[],[],[]


for name_tran in tqdm(list(transcriptions.keys())[:]): #iterate over all transcriptions keys (ID of the transcription)
    text_tokenise = nlp(str(transcriptions[name_tran])) #run spacy analysis over the corresponding transcription string
    for sentence in text_tokenise.sents: #iterrate over sentence object defined by spacy (forced sentence separator '\n' was defined at line 27)
        raw_utterence = str(sentence[3:-1])
        id = int(str(sentence[0]))
        role = str(sentence[1])
        tokensent = []
        lemsent = []
        possent = []
        for word in sentence[3:-1]: #iterrate over word object in the sentence and get lemma and pos
            token = str(word)
            lemme = word.lemma_
            pos = word.pos_
            tokensent.append(token)
            lemsent.append(lemme)
            possent.append(pos)
        n_token = len(tokensent) #append all the defined value of the word in the corresponding list
        ids.append(id)
        tokensents.append(tokensent)
        lemsents.append(lemsent)
        possents.append(possent)
        n_tokens.append(n_token)
    del text_tokenise
    gc.collect()

        
print('---------------------------------------------------------')
print('Merging result and saving')
print('---------------------------------------------------------')

# putting the generated list in one dictionnary
df_final = {'id': ids, 'token': tokensents,
               'lemme': lemsents, 'POS': possents, 'n_token': n_tokens}
#'syllable': sylsents, 'nb_syllable': n_sylsents,

dataresult = pd.DataFrame(df_final) # putting the dictionnary into a Datafile
print(dataresult)
print('Nb de linge dans data_initial :',len(df))
print('Nb de ligne dans data_final :',len(dataresult))

datafinal = pd.merge(df, dataresult, on="id") #merging the initial data and the result data


datafinal.to_csv('data_fench_corpa_tokenise2.csv', sep = ',', encoding='utf-8') # saving the Datafile
