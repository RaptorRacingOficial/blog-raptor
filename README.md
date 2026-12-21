# Blog Raptor Racing

Site estático de blog.raptorracing.com.br.

- Posts: `src/posts/AAAA-MM-DD-slug.md` (cabeçalho entre `---`; `status: rascunho` esconde o post).
- Produtos citáveis: `src/products.json`. No texto: `[[produto:chave|nota]]` vira cartão; `[texto](produto:chave)` vira link.
- Gerar: `pip install -r requirements.txt && python3 build.py` → pasta `dist/`.
- Cloudflare Pages: comando de build `pip install -r requirements.txt && python3 build.py`, pasta de saída `dist`.
