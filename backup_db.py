from datetime import datetime
from pathlib import Path
import shutil


def fazer_backup_banco(
    caminho_db: str = "comercio.db",
    pasta_backups: str = "backups",
    manter_ultimos: int = 20,
) -> Path | None:
    origem = Path(caminho_db)
    if not origem.exists():
        return None

    destino_dir = Path(pasta_backups)
    destino_dir.mkdir(parents=True, exist_ok=True)

    carimbo = datetime.now().strftime("%Y%m%d_%H%M%S")
    destino = destino_dir / f"{origem.stem}_{carimbo}{origem.suffix}"
    shutil.copy2(origem, destino)

    if manter_ultimos > 0:
        arquivos = sorted(
            destino_dir.glob(f"{origem.stem}_*{origem.suffix}"),
            key=lambda p: p.stat().st_mtime,
            reverse=True,
        )
        for antigo in arquivos[manter_ultimos:]:
            antigo.unlink(missing_ok=True)

    return destino