# Fonte dos fluxogramas

`nunito-pdf.ttf` é uma instância estática de peso 450 da fonte variável local
`nunito.ttf`, distribuída sob a licença SIL Open Font License em `NUNITO-OFL.txt`.
A instância fixa evita que leitores PDF usem o peso padrão 200, demasiado fino.

Preparação realizada com FontTools 4.61.1:

```python
from fontTools.ttLib import TTFont
from fontTools.varLib.instancer import instantiateVariableFont
font = instantiateVariableFont(TTFont('nunito.ttf'), {'wght': 450})
font.save('nunito-pdf.ttf')
```

FontTools não é dependência de execução. O PDF incorpora a instância local;
a interface mantém a fonte variável original e suas dimensões aprovadas.
