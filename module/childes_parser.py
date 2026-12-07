# -*- coding: utf-8 -*-
# ---------------------------------------------------------
# Author: Félix Thibaud
# Created on: 2025-04-13
# Description: CHILDES parser
# MIT License
# ---------------------------------------------------------

import os
import regex as re
from tqdm import tqdm
import pandas as pd
import statistics

def preprocess_raw_chat_line(raw_utter):
    # - <bla> [/] répétition         ok [//] ou [///] répétion méta (exlure)
    # - bla [/] bla répétition       ok
    # - “ ” citation                 ok
    # - mot [?] et [= mot] doute     ok
    # + (m)ot elision                ok
    # - <blabla> [=! paraling] ou 0 [=! paraling] ok
    # - (.) (..) (...) pause         ok
    # - 0 ou 0word   not pronnonced  ok ex : 0le [?]
    # - &=action ex : @=gasps .      ok
    # - &~ko                         ok
    # - = @c @f @i @q @o mots spéciaux => (traiter les @ individuellement)
    # - = xxx innitelligible         ok
    # - = yyy transpho               ok
    # + = Sam  Caps pour nom propre  ok
    # - = sy^llabe pause             ok
    # + = &hésitation                ok
    # + = mot+composé                ok             
    # interpretation ex : ce serait <pour jouer> [!!]    non
    # incertitude : <où il est> [?]   non
    # a:h pour ah! -> filter les :    non
    # [+ G] à la fin                  non
    # - double virgule : blabla „ blabla ok
    # faire des [% sch=les] tresses elle [= another Barbie] non (york corpus)
    # punctuation finale ex : +... +/= +//. non
    # + blabla .< chevauchement        non

    special_markers: list[str] = [
    "@b",  # babbling
    "@c",  # child-invented form
    "@d",  # dialect form
    "@f",  # family-specific form
    "@g",  # general special form
    "@i",  # interjection or interaction
    "@k",  # multiple letters (e.g., abcd@k)
    "@l",  # letter (e.g., b@l)
    "@ls", # letter plural (e.g., p@ls)
    "@n",  # neologism (new word)
    "@o",  # onomatopoeia (e.g., woofwoof@o)
    "@p",  # phonological consistent form
    "@q",  # metalinguistic use (often seen as @q-s)
    "@s:xxx", # second-language form (generalized pattern, e.g., @s:hu)
    "@si", # singing
    "@sl", # signed language
    "@sas",# sign & speech
    "@t",  # test word
    "@wp", # word play
    "@x:xxx", # excluded words (generalized pattern, e.g., @x:stuff)
    "@z:xxx", # user-defined code (generalized pattern, e.g., @z:rtfd)
    ]
    excluded_special_markers: list[str] = [
    "@b",  # babbling
    #"@c",  # child-invented form
    "@d",  # dialect form
    "@f",  # family-specific form
    "@g",  # general special form
    "@i",  # interjection or interaction
    "@k",  # multiple letters (e.g., abcd@k)
    "@l",  # letter (e.g., b@l)
    "@ls", # letter plural (e.g., p@ls)
    #"@n",  # neologism (new word)
    "@o",  # onomatopoeia (e.g., woofwoof@o)
    "@p",  # phonological consistent form
    "@q",  # metalinguistic use (often seen as @q-s)
    "@s:xxx", # second-language form (generalized pattern, e.g., @s:hu)
    "@si", # singing
    "@sl", # signed language
    "@sas",# sign & speech
    "@t",  # test word
    "@wp", # word play
    "@x:xxx", # excluded words (generalized pattern, e.g., @x:stuff)
    "@z:xxx", # user-defined code (generalized pattern, e.g., @z:rtfd)
    ]
    excluded_pattern = "|".join(sorted(excluded_special_markers, key=len, reverse=True))
    excluded_regex = rf"\b\w*(?:{excluded_pattern})\b\s*"
    strip_markers = [m for m in special_markers if m not in excluded_special_markers]
    strip_pattern = "|".join(sorted(strip_markers, key=len, reverse=True))
    strip_regex = rf"(\b\w*)(?:{strip_pattern})\b"

    utter = raw_utter
    if re.findall(r"\<.*?\>",utter): # if <word> selection
        split_chevron = re.split(r"(\<.*?\>)",utter)
        part_to_pop = []
        for idx,part in enumerate(split_chevron):
            if re.findall(r"\[\/\]|\[\/\/\]|\[\/\/\/\]",part): # '<word> [///]' => ''
                split_chevron[idx] = re.sub(r"\[\/\]|\[\/\/\]|\[\/\/\/\]",'',split_chevron[idx],1)
                part_to_pop.append(idx-1)
            if re.findall(r"\[\=.*?\]",part): # '<word word> [=! para]' => 'word word'
                split_chevron[idx] = re.sub(r"\[\=\!.*?\]",'',split_chevron[idx],1)
                split_chevron[idx-1] = re.sub('<|>','',split_chevron[idx-1])
        for idx in sorted(part_to_pop, reverse=True):
            del split_chevron[idx]
        utter = ''.join([part for part in split_chevron])
    if re.findall(r"\[\/\]|\[\/\/\]|\[\/\/\/\]",utter): # 'word1 word2 [/] word3' => 'word1 word3'
        basic_split = re.split(r' ',utter)
        part_to_pop = []
        for idx,part in enumerate(basic_split):
            if re.findall(r"\[\/\]|\[\/\/\]|\[\/\/\/\]",part):
                part_to_pop.append(idx-1)
                part_to_pop.append(idx)
        for idx in sorted(part_to_pop, reverse=True):
            del basic_split[idx]
        utter = ' '.join([part for part in basic_split])
    if re.findall("“|”",utter): # 'word1 xxx ' => 'word1'
        utter = re.sub("“|”",'',utter)
    if re.findall(r"\[\=.*?\!.*?\]",utter): # 'word1 word2 [=! rit]' => 'word1 word2'
        utter = re.sub(r"\[\=.*?\!.*?\]",'',utter)
    if re.findall(r"\[\?\]",utter): # 'word1 word2 [?]' => 'word1 word2'
        utter = re.sub(r"\[\?\]",'',utter)
    if re.findall(r"\[\*\]",utter): # 'word1 word2 [*]' => 'word1 word2'
        utter = re.sub(r"\[\*\]",'',utter)
    if re.findall(r"&=\w+",utter): # '0word1 word2 0' => ' word2 0'
        utter = re.sub(r"&=\w+",'',utter)
    if re.findall(r"0",utter): # '0 word1 word2 0' => 'word1 word2'
        utter = re.sub(r"0",'',utter)
    if re.findall(r"&=\w+",utter): # 'word1 &=word2 word3' => 'word1 word2'
        utter = re.sub(r"&=\w+",'',utter)
    if re.findall(r"&~\w+",utter): # 'word1 &~word2 word3' => 'word1 word2'
        utter = re.sub(r"&~\w+",'',utter)
    if re.findall(r"&",utter): # 'word1 &word2 ' => 'word1 word2'
        utter = re.sub(r"&",'',utter)
    if re.findall("„",utter): # 'word1 ,, word2 ' => 'word1 , word2'
        utter = re.sub("„",',',utter)
    if re.findall(r"\(\.\)|\(\.\.\)|\(\.\.\.\)",utter): # '(.) word (..) word (...)' => 'word word'
        utter = re.sub(r"\(\.\)|\(\.\.\)|\(\.\.\.\)",'',utter)
    if re.findall(r"\(|\)",utter): # 'wor(d1) wor(d2) ' => 'word1 word2'
        parent_pattern = r"\((.*?)\)"
        utter = re.sub(parent_pattern, r"\1", utter) # for keeping word orthography filling
        #utter = re.sub(r"\(|\)",'',utter) #for removing
    if re.findall("www",utter): # 'word1 www ' => 'word1'
        utter = re.sub("www",'',utter)
    if re.findall("yyy",utter): # 'word1 yyy ' => 'word1'
        utter = re.sub("yyy",'',utter)
    if re.findall("",utter): # 'word1 xxx ' => 'word1'
        utter = re.sub("xxx",'',utter)
    if re.search(r'\bmm\b', utter):
        utter = re.sub(r'\bmm\b', 'hum', utter)
    if re.findall(r"\^",utter): # 'syll^ble word' => 'syllable word'
        utter = re.sub(r"\^",'',utter)
    utter = re.sub(excluded_regex, "", utter) # exclude word with @ suffix in exclude list
    utter = re.sub(strip_regex, "", utter) # strip @pattern in word with @
    if re.findall(r"\@.*?\s",utter): # 'word1@i:eng word2 ' => 'word1 word2'
        utter = re.sub(r"\@.*?\s",' ',utter)
    if re.findall(r"\[%.*]"):
        utter = re.sub(r"\[%.*]",' ',utter)
    if re.findall(r"(\[.*?[\=|\:].*?\])",utter): # 'word1 word2 [= word3]' => 'word1 word3'
        split_part = re.split(r'(\[.*?[\=|\:].*?\])',utter)
        #print(split_part)
        part_to_pop = []
        for idx,part in enumerate(split_part):
            if re.findall(r"(\[.*?[\=|\:].*?\])",part):
                part_to_pop.append(idx)
                new_part = re.sub(r'\[.*?[\=|\:]','',split_part[idx])[:-1]
                #print(new_part,'ex')
                words = split_part[idx-1].strip().split(' ')
                #print(words)
                words[-1] = new_part
                words = ' '.join([word for word in words])
                split_part[idx-1] = words
        for idx in sorted(part_to_pop, reverse=True):
            del split_part[idx]
        utter = ''.join([part for part in split_part])
    utter = re.sub(r"\s+", " ", utter).strip()
    return utter

def parse_metadata(transcript, filename, transcript_id, participant_ids):
    '''
    Parsing metadata from one .cha file
    into a python dict
    
    Parameters
    ----------
    transcript : 
    Parameter description
    
    Returns
    -------
    dict : all the metadata content in a dict
    dict : all the participant_id from the global parsing
    '''
    # collect all metadata lines
    raw_metadata = [line for line in transcript if line and line[0].startswith('@')]
    basic_line = ['@Begin\n','@End\n','@UTF8\n']
    participants, ids = [], []

    for line in raw_metadata:
        # Ensure the line has at least 2 elements
        if len(line) < 2:
            if line[0] not in basic_line:
                print(f"⚠️ Skipping a line in {filename} metadata")
                print('line :', line)
            continue
        tag, content = line[0], line[1]
        if tag == '@Participants:':
            participants = [p.strip() for p in content.split(',')]
        elif tag == '@ID:':
            ids.append(content.split('|'))  # should have 10 elements

    # prepare metadata dictionary
    meta = {
        'codeb': [], 'roleb': [], 'file_name': [], 'transcript_id': [],
        'participant_id': [], 'participant_name': [], 'lang': [], 'corpus': [], 'code': [],
        'age': [], 'sex': [], 'group': [], 'SES': [], 'role': [],
        'education': [], 'custom': []
    }

    for idx, participant in enumerate(participants):
        parts = participant.split()
        if len(parts) < 2 or idx >= len(ids):
            continue  # skip malformed or unmatched entries
        # assign a unique overall corpus participant_id 
        unique_name = parts[-2] + ' ' + ids[idx][1]
        
        if unique_name not in participant_ids:
            count_id = len(participant_ids) + 1
            participant_ids[unique_name] = count_id
        
        meta['codeb'].append(parts[-2])
        meta['roleb'].append(parts[-1])
        meta['file_name'].append(filename)
        meta['transcript_id'].append(transcript_id)
        meta['participant_id'].append(participant_ids[unique_name])
        meta['participant_name'].append(unique_name)

        id_fields = ids[idx] + [''] * (10 - len(ids[idx]))  # pad if missing
        (lang, corpus, code, age, sex, group, ses, role, edu, custom) = id_fields[:10]

        meta['lang'].append(lang)
        meta['corpus'].append(corpus)
        meta['code'].append(code)
        meta['age'].append(age)
        meta['sex'].append(sex)
        meta['group'].append(group)
        meta['SES'].append(ses)
        meta['role'].append(role)
        meta['education'].append(edu)
        meta['custom'].append(custom)

    return meta, participant_ids

def age_to_days(age):
    '''
    Converting the CHILDES age format (like 1;02;10) to days (Julian calendar average)
    '''
    days = None
    if type(age) is str and age != '':
        year_month_day = age.split(';')
        year = int(year_month_day[0])
        month_day = year_month_day[1]
        if '.' in month_day:
            month_day = month_day.split('.')
            try:
                month = int(month_day[0])
            except:
                month = 0
            try:
                day = int(month_day[1])
            except:
                day = 0
        else: 
            month = 0
            day = 0
        days = (year * 365.25) + (month * 30.4375) + day # julian average (4 year cycle)
    #else:
        #print('age : ',age)
    return days

def parse_lines(transcript, metadata, transcript_name):
    '''
    Parsing each lines from a cha. file to dataframe
    
    Parameters
    ----------
    transcript : a pre processed transcript version of a .cha file, 
    line by line, and seperated in two part 1- the tag of the line and 
    2- the content of the line
    metadata : the metadata of that .cha file as a dict
    transcript: the file name as a string

    Returns
    -------
    df : a dataframe where each line contains the line content and the metadata
    associated with it's corresponding value
    '''
    def get_target_age(meta):
        if 'Target_Child' not in meta['role']:
            return None
        ages = [age_to_days(meta['age'][i]) for i, r in enumerate(meta['role']) if r == 'Target_Child' and meta['age'][i]]
        return statistics.mean(ages) if ages else None

    # List and dict
    data, current = [], {'utterance': '', 'gra': '', 'mor': '', 'pho': '', 'act': '', 'com': '', 'sit': ''}
    code, oldtype, target_age = '', '*', get_target_age(metadata)
    tag_fields = {'%gra:','%mor:','%pho:','%act:','%com:','%sit:'}
    id_line = 0

    for type_tag, content in (l for l in transcript if len(l) == 2):
        id_line += 1
        # continuation line
        if not type_tag:
            if oldtype == '*': current['utterance'] += ' ' + content
            elif oldtype in tag_fields: current[oldtype[1:-1]] += ' ' + content
            continue

        # new speaker: save previous utterance
        if type_tag.startswith('*') and current['utterance']:
            data.append({'transcript_name': transcript_name, 'code': code, **current})
            current = {k: '' for k in current}
        
        # update current fields
        if type_tag.startswith('*'):
            code = type_tag[1:-1]
            current['utterance'] = content
        elif type_tag in tag_fields:
            current[type_tag[1:-1]] = content
        oldtype = type_tag

    # save last utterance
    if current['utterance']:
        data.append({'transcript_name': transcript_name, 'code': code, **current})

    # If no utterance found, return empty DataFrame
    if not data:  # nothing parsed
        print(f"⚠️ Skipping {transcript_name}: no speaker lines found.")
        return pd.DataFrame(columns=[
            'transcript_name', 'transcript_id', 'corpus', 'transcript_order',
            'participant_id', 'code', 'role', 'age', 'target_age', 'utterance',
            'mor', 'gra', 'pho', 'act', 'com', 'sit'
        ])

    # --- Merge metadata ---
    df = pd.DataFrame(data)
    meta_df = pd.DataFrame(metadata)

    ''' # for debugging
    if len(df) == 0:
        print(transcript)
        print("DEBUG:", transcript_name)
        print("df columns:", df.columns.tolist())
        print("meta_df columns:", meta_df.columns.tolist())
        print("data length:", len(df))
    '''
    df = df.merge(meta_df, on='code', how='left')
    df['target_age'] = target_age
    df['transcript_order'] = range(1, len(df) + 1)
    df['age'] = df['age'].apply(age_to_days)

    ''' # --- For checking the result ---
    for line in transcript:
        print(line)
    for utter in df['utterance']:
        print(utter)
    '''
    return df

def parse_chat_folder(data_path):
    '''
    Parsing each .cha file in a given folder
    
    Parameters
    ----------
    data_path : the full folder data_path as a string

    Returns
    -------
    df : a dataframe containing all the lines and associated metadata of all
    the .cha file present in the targeted folder
    '''
    print('-----------------------------------------------------------')
    print(f'Reading all the cha. files in {data_path} and saving it into a Python Dict')
    print('-----------------------------------------------------------')

    transcript_save = {}

    filelist = os.listdir(data_path)
    filelist.sort()
    basic_line = ['@Begin\n','@End\n','@UTF8\n']
    print('Nb. of files : ',len(filelist))
    for file in tqdm(filelist[:]): # <- change section here to test less files
        if file.endswith(".cha"):
            transcript = open(os.path.join(data_path,file),'r',encoding = 'utf-8')
            transcript_lines = transcript.readlines()
            transcript_as_list = []
            for idx, line in enumerate(transcript_lines):
                line = line.split('\t') # check if line has a tab separation (content line)
                if len(line) == 2:
                    line[1] = re.sub('\x15.*\x15','',line[1]) # remove bullet time
                    line[1] = re.sub('\n','',line[1]) # remove linebreak
                elif not any(tag in line for tag in basic_line): # check if non tab line is not basic_line
                    print(f"⚠️ Line with no tab or basic_line in File : {file}")
                    print(f"Line {idx} : {line}")
                transcript_as_list.append(line)
            transcript_save[file] = transcript_as_list

    #print(transcript_save)

    transcript_id = 0
    participant_ids = {}
    all_dfs = []

    print('---------------------------------------------------------')
    print('Parsing each .cha file into a DataFrame')
    print('---------------------------------------------------------')

    for transcript_name in tqdm(transcript_save.keys()):
        transcript_id += 1
        transcript = transcript_save[transcript_name]
        metadata , participant_ids = parse_metadata(transcript,transcript_name,transcript_id,participant_ids)
        parsed_transcript = parse_lines(transcript,metadata,transcript_name)
        all_dfs.append(parsed_transcript)

    # keep only non-empty DataFrames
    all_dfs = [df for df in all_dfs if not df.empty]
    if all_dfs:
        final_df = pd.concat(all_dfs, ignore_index=True)
    else:
        final_df = pd.DataFrame()
    final_df.index.name = 'id'

    print('---------------------------------------------------------')
    print('Preprocess lines to get cleaned utterance')
    print('---------------------------------------------------------')

    final_df['clean_uter'] = tqdm(
        (preprocess_raw_chat_line(v) for v in final_df['utterance']),
        total=len(final_df),
    )
    print(final_df)

    return final_df

# ---------------------------------------------------------
# Param
# ---------------------------------------------------------

run_as_test = False
saving = False
save_name = 'french_corpa_parsed1.tsv'

# run main function
if run_as_test == True:
    current_dir = os.getcwd()
    doc_path = os.path.dirname(current_dir)
    data_folder_location = os.path.join(doc_path,'data')
    raw_data_folder_location = os.path.join(doc_path,'data/French-Corpa')
    result_folder_location = os.path.join(doc_path,'results')


    final_df = parse_chat_folder(raw_data_folder_location)
    print(final_df)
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
                final_df.to_csv(out_file, sep='\t', encoding='utf-8')
                print('-' * 50)
                print('Saving successful')
                print('-' * 50)
        else:
            final_df.to_csv(out_file, sep='\t', encoding='utf-8')

            print('---------------------------------------------------------')
            print('Saving successful')
            print('---------------------------------------------------------')
    
    else:
        print('---------------------------------------------------------')
        print('Saving set to false')
        print('---------------------------------------------------------')
    
