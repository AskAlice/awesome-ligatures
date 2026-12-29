"""Looks every name up on PubChem and writes src/compounds.json: {name: SMILES}. Run only to change the list."""
import json, time, urllib.parse, urllib.request
from concurrent.futures import ThreadPoolExecutor
ASK = {   # name typed -> name to look up when they differ
 'Spearmint': '(R)-(-)-carvone', 'Caraway': '(S)-(+)-carvone', 'Muscone': '(R)-muscone', 'Glucose': 'D-glucopyranose', 'Camphor': '(+)-camphor', 'Vitamin A': 'retinol',
 'Vitamin B3': 'niacin', 'Vitamin B6': 'pyridoxine', 'Vitamin D3': 'cholecalciferol', 'Vitamin E': 'alpha-tocopherol', 'Vitamin C': 'ascorbic acid', 'TNT': '2,4,6-trinitrotoluene', 'DEET': 'diethyltoluamide',
 'Rubbing alcohol': 'isopropanol', 'Alcohol': 'ethanol', 'Vinegar': 'acetic acid', 'Fructose': 'D-fructopyranose', 'DMSO': 'dimethyl sulfoxide', 'GABA': 'gamma-aminobutyric acid'}
FIX = {   # PubChem's default record is an uncommon tautomer; these are the textbook forms
 'Indigo': 'O=C1/C(=C2/C(=O)c3ccccc3N2)Nc2ccccc21', 'Adenine': 'Nc1ncnc2[nH]cnc12', 'Guanine': 'Nc1nc2[nH]cnc2c(=O)[nH]1', 'Cytosine': 'Nc1cc[nH]c(=O)n1'}
NAMES = '''Caffeine,Aspirin,Capsaicin,Vanillin,Spearmint,Caraway,Adrenaline,Glucose,Vitamin C,Penicillin G,Testosterone,Cholesterol,Hypericin,Morphine,Strychnine,Camphor,Pyrene,Oleic acid,Muscone,Cyclosporine,TNT,Water,
Serotonin,Ibuprofen,Nicotine,Anthracene,Dopamine,Melatonin,Histamine,Epinephrine,Noradrenaline,Acetylcholine,GABA,Paracetamol,Acetaminophen,Naproxen,Ketamine,Lidocaine,Diazepam,Fluoxetine,Sertraline,Metformin,Warfarin,Codeine,Quinine,Atropine,Amoxicillin,Loratadine,Omeprazole,Cetirizine,Salbutamol,Diphenhydramine,Theobromine,Theophylline,
Estradiol,Progesterone,Cortisol,Vitamin A,Vitamin B3,Vitamin B6,Vitamin D3,Vitamin E,Retinol,Niacin,Riboflavin,Biotin,Folic acid,Ascorbic acid,
Menthol,Limonene,Carvone,Eugenol,Thymol,Cinnamaldehyde,Citral,Geraniol,Linalool,Benzaldehyde,Piperine,Curcumin,Resveratrol,Quercetin,Allicin,Coumarin,Indigo,Methyl salicylate,Anethole,Raspberry ketone,Isoamyl acetate,Ethyl butyrate,
Fructose,Sucrose,Lactose,Sorbitol,Xylitol,Aspartame,Saccharin,Citric acid,Lactic acid,Malic acid,Tartaric acid,Oxalic acid,Benzoic acid,Salicylic acid,Stearic acid,Palmitic acid,Linoleic acid,Butyric acid,Acetic acid,Formic acid,
Glycine,Alanine,Valine,Leucine,Isoleucine,Serine,Threonine,Cysteine,Methionine,Proline,Phenylalanine,Tyrosine,Tryptophan,Histidine,Lysine,Arginine,Aspartic acid,Glutamic acid,Asparagine,Glutamine,
Adenine,Guanine,Cytosine,Thymine,Uracil,Adenosine,Urea,Creatine,Taurine,
Methane,Ethane,Propane,Butane,Hexane,Octane,Ethylene,Acetylene,Methanol,Ethanol,Alcohol,Isopropanol,Rubbing alcohol,Vinegar,Glycerol,Ethylene glycol,Acetone,Formaldehyde,Acetaldehyde,Ammonia,Chloroform,Acetonitrile,DMSO,Diethyl ether,Ethyl acetate,Tetrahydrofuran,Benzene,Toluene,Phenol,Aniline,Styrene,Naphthalene,Pyridine,Pyrrole,Furan,Thiophene,Imidazole,Indole,Purine,Quinoline,Cyclohexane,Cyclopropane,Biphenyl,Phenanthrene,DEET,DDT'''.replace('\n', '').split(',')


def get(n):
    u = 'https://pubchem.ncbi.nlm.nih.gov/rest/pug/compound/name/' + urllib.parse.quote(ASK.get(n, n), safe='') + '/property/SMILES,Title/JSON'
    for k in range(5):
        try:
            p = json.load(urllib.request.urlopen(u, timeout=30))['PropertyTable']['Properties'][0]
            time.sleep(.6); return n, p['SMILES'], p.get('Title')
        except Exception as e:
            err = e
            if getattr(e, 'code', 0) == 404: break
            time.sleep(1 + 2 * k)
    return n, None, repr(err)


if __name__ == '__main__':
    assert len(set(NAMES)) == len(NAMES)
    with ThreadPoolExecutor(3) as p: R = list(p.map(get, NAMES))
    for n, s, t in R: print(n, '|', t, '|', s)
    json.dump({n: FIX.get(n, s) for n, s, _ in R if s}, open('src/compounds.json', 'w'), indent=1)
    print(len(R), 'asked;', [n for n, s, _ in R if not s], 'missing')
