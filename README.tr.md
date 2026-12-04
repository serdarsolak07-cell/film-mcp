# film mcp

Kendi film ve içerik arama asistanınız. Kaydettiğiniz sitelerin **kendi arama sayfalarını** kullanarak arama yapar, sonuçları site bazında listeler, linki verir ve isterseniz tarayıcınızda açar. Dış arama motoru kullanmaz; yalnızca sizin eklediğiniz kaynaklara bakar.

İki parçadan oluşur:

- **MCP sunucusu** (`film-mcp`) — Claude Desktop, Capy, Cursor gibi istemcilerle sohbet ederek kaynak ekleme, arama ve açma.
- **Web arayüzü** (`film-mcp-web`) — aynı veriyi yöneten tek sayfa panel.

Varsayılan arayüz dili **İngilizce**dir. Türkçe için aşağıdaki [Dil](#dil) bölümüne bakın. İngilizce kurulum ve MCP ayarının ayrıntılı hali [README.md](README.md) dosyasındadır.

## Hızlı kurulum

```bash
cd "/path/to/film mcp"
./install.sh
./start-web.sh --language tr
```

| Komut | Ne yapar |
| --- | --- |
| `.venv/bin/film-mcp` | MCP sunucusu (stdio) |
| `.venv/bin/film-mcp-web` | Web arayüzü: `http://127.0.0.1:8776/` |

## Dil

Kullanıcıya görünen metinler (MCP araç açıklamaları ve mesajları, web arayüzü, komut satırı yardımı) İngilizce ve Türkçe olarak sunulur.

Öncelik sırası:

1. `FILM_MCP_LANGUAGE=tr` veya `en` (önerilen)
2. `LANGUAGE=tr`
3. `LANG=tr_TR.UTF-8`
4. Aksi halde İngilizce

```bash
FILM_MCP_LANGUAGE=tr ./start-web.sh
FILM_MCP_LANGUAGE=tr .venv/bin/film-mcp
```

Web arayüzündeki **EN / TR** düğmesi dili değiştirir ve seçimi tarayıcıda saklar. `http://127.0.0.1:8776/?lang=tr` de kullanılabilir.

MCP istemcisinde:

```json
{
  "mcpServers": {
    "film-arama": {
      "command": "/PATH/TO/film-mcp/.venv/bin/film-mcp",
      "env": {
        "FILM_MCP_LANGUAGE": "tr"
      }
    }
  }
}
```

Araç adları (`site_ekle`, `film_ara` vb.) her iki dilde de aynı kalır.

## Sohbet komutları

```
Bu siteyi FilmKey ismiyle kaydet: https://filmkey.org
Kayıtlı sitelerimde Matrix filmini ara
Sadece DiziBox ve FilmKey'de "Breaking Bad" ara
3. sonucu aç
Son aramayı göster
FilmKey kaynağını sil
Kayıtlı sitelerimi listele
```

## Veri

- `data/sites.json` — kaynak tanımları (çalışırken oluşur, depoya eklenmez)
- `data/last_search.json` — son aramanın numaralı sonuçları
- Başka bir klasör için: `FILM_MCP_DATA=/yol/klasor`

Testler: `./.venv/bin/python -m pytest tests -q`

## Lisans

MIT Lisansı. Telif hakkı (c) 2026 Serdar Solak. Ayrıntılar [LICENSE](LICENSE) dosyasındadır.
