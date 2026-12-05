from huggingface_hub import snapshot_download
for model,folder in [('google/bert_uncased_L-2_H-128_A-2','bert'),('HuggingFaceTB/SmolLM2-135M-Instruct','chat')]:
    snapshot_download(model,local_dir=f'models/{folder}',allow_patterns=['*.json','vocab.txt','model.safetensors','README.md','LICENSE*'])
print('In .env.bat: set NLP_BERT_PATH=models/bert and set NLP_CHAT_PATH=models/chat')
