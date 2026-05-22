# Guia de Upload e Monitoramento de Progresso

Para oferecer uma experiência "Premium" e interativa ao usuário durante o upload de fotos e vídeos pesados, recomendamos dividir a interface em **4 estados visuais**.

## 1. Upload em Segundo Plano (Client-side)
Use o evento `onUploadProgress` do Axios ou o `XHR` nativo para mostrar uma barra de progresso real enquanto os bytes saem do navegador do usuário.

```javascript
// Exemplo com Axios
axios.post('/api/v1/products/{id}/media', formData, {
  onUploadProgress: (progressEvent) => {
    const percentCompleted = Math.round((progressEvent.loaded * 100) / progressEvent.total);
    updateUI('Enviando arquivos...', percentCompleted);
  }
});
```

## 2. Processamento no Servidor (Marca d'Água)
Quando o upload atingir 100%, os arquivos já estão no servidor, mas a requisição ainda não terminou. É neste momento que o `Pillow` e o `MoviePy` estão trabalhando.

**Guideline para o Front:**
- Mude o status para **"Processando e Aplicando Marca d'Água..."**.
- Exiba um spinner ou uma animação de brilho sobre a imagem.
- Como o processamento pode levar de 2 a 10 segundos (dependendo do vídeo), não deixe a tela travada.

## 3. Estados de Processamento Sugeridos
Recomendamos um componente de `StatusSteper`:

1.  🟡 **Preparando**: Validando tipos de arquivo localmente.
2.  🔵 **Enviando**: (Barra de progresso 0-100%).
3.  🟣 **Protegendo**: "Aplicando sua marca d'água oficial..." (Animação infinita).
4.  🟢 **Concluído**: Exibir o carrossel com as novas URLs recebidas.

## 4. Otimização de Imagem
O servidor agora converte automaticamente todas as fotos para **JPEG Otimizado** com qualidade balanceada (85). 
- Isso garante que uma imagem de 2MB não vire 20MB.
- Reduz o tempo de carregamento para os clientes que visualizarem o produto.

---
**Dica de Performance:** Se o vídeo for muito longo, considere avisar ao usuário que o processamento de vídeos pode levar alguns segundos extras.
