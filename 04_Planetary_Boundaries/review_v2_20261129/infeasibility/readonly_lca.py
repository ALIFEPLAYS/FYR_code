"""Read existing PB project matrices without importing/writing Brightway."""
from pathlib import Path
import hashlib
import io
import json
import pickle
import sqlite3
import zipfile

import numpy as np
from scipy.sparse import coo_matrix
from scipy.sparse.linalg import splu

PROJECT = Path.home() / 'Library/Application Support/Brightway3/bw_ecoinvent_3_12_cutoff__lldpe_pb.f125662a'
CATEGORIES = ['Climate Change', 'Ocean Acidification', 'Change in Biosphere Integrity',
              'Phosphorus Cycle', 'Nitrogen Cycle', 'Atmospheric Aerosol Loading',
              'Freshwater Use', 'Stratospheric Ozone Depletion', 'Land-system Change']


def sha(path):
    h = hashlib.sha256()
    with Path(path).open('rb') as handle:
        for block in iter(lambda: handle.read(2**20), b''):
            h.update(block)
    return h.hexdigest()


class ReadOnlyLCA:
    def __init__(self, project=PROJECT, factorize=True):
        self.project = Path(project)
        self.db = self.project / 'lci/databases.db'
        with sqlite3.connect(f'file:{self.db}?mode=ro', uri=True) as connection:
            self.metadata = {int(i): pickle.loads(blob) for i, blob in
                             connection.execute('select id,data from activitydataset')}
        self.by_code = {d['code']: i for i, d in self.metadata.items()}
        source = self.project / 'processed/ecoinvent-312-cutoff.da91bd11.zip'
        self.protected = {str(p): sha(p) for p in (source, self.db, self.project/'methods.json')}
        with zipfile.ZipFile(source) as archive:
            def arr(matrix, field):
                return np.load(io.BytesIO(archive.read(f'ecoinvent-3.12-cutoff_{matrix}_matrix.{field}.npy')))
            ti, td, flip = arr('technosphere', 'indices'), arr('technosphere', 'data'), arr('technosphere', 'flip')
            bi, bd = arr('biosphere', 'indices'), arr('biosphere', 'data')
        self.ids = np.unique(np.r_[ti['row'], ti['col']])
        self.bios = np.unique(bi['row'])
        self.T = coo_matrix((td*np.where(flip, -1, 1),
                             (np.searchsorted(self.ids, ti['row']), np.searchsorted(self.ids, ti['col']))),
                            shape=(len(self.ids), len(self.ids))).tocsc()
        self.B = coo_matrix((bd, (np.searchsorted(self.bios, bi['row']), np.searchsorted(self.ids, bi['col']))),
                            shape=(len(self.bios), len(self.ids))).tocsr()
        methods = {key[-1]: meta for key, meta in json.loads((self.project/'methods.json').read_text())
                   if key[0] == 'Planetary Boundaries'}
        self.CF = np.zeros((len(CATEGORIES), len(self.bios)))
        self.units = {}
        for j, category in enumerate(CATEGORIES):
            meta = methods[category]
            self.units[category] = meta['unit']
            path = self.project/'processed'/(meta['abbreviation']+'.zip')
            self.protected[str(path)] = sha(path)
            with zipfile.ZipFile(path) as archive:
                indices = np.load(io.BytesIO(archive.read(next(n for n in archive.namelist() if n.endswith('.indices.npy')))))
                data = np.load(io.BytesIO(archive.read(next(n for n in archive.namelist() if n.endswith('.data.npy')))))
            present = np.isin(indices['row'], self.bios)
            np.add.at(self.CF[j], np.searchsorted(self.bios, indices['row'][present]), data[present])
        self.direct_scores = np.asarray(self.B.T @ self.CF.T).T
        self.lu = splu(self.T) if factorize else None

    def solve(self, code, amount=1.):
        if self.lu is None:
            self.lu = splu(self.T)
        demand = np.zeros(len(self.ids))
        demand[np.searchsorted(self.ids, self.by_code[code])] = amount
        supply = self.lu.solve(demand)
        residual = float(np.max(np.abs(self.T @ supply - demand)))
        if residual > 1e-7:
            raise ValueError(f'Sparse-solve residual {residual} for {code}')
        inventory = np.asarray(self.B @ supply).ravel()
        return dict(code=code, amount=amount, supply=supply, inventory=inventory,
                    scores=self.CF @ inventory, residual=residual)

    def verify_unchanged(self):
        for path, digest in self.protected.items():
            if sha(path) != digest:
                raise ValueError(f'Existing PB project file changed: {path}')
        return True
