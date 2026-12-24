"""Copyright (c) 2026 Edward Chalk <edward.chalk@sapientronic.ai>. MIT licence; see LICENSE.

Imports and names: the import lines of every file name the standard library only; no file names a particular engine
that uses the package, or any field of such an engine's own output (specification 7.3).

The forbidden names are held below as sha256 digests of their lower-case spelling, so that this file, which is itself
one of the files read, does not carry them. They are the names of two engines that use the package, the fields,
states, files and objects of their own output, and none of the words the form itself uses (such as said, kind or
inputs), which could not be forbidden. Every file under holeform/ and tests/ is read: modules, tests, fixtures and
the schema. A word matches when a token of the file, in lower case, is one of the names; tokens are runs of letters,
digits and underscores, and also runs that include hyphens.
"""
import ast
import hashlib
import pathlib
import re
import sys
import unittest

import support

PACKAGE = support.ROOT / "holeform"
TESTS = support.ROOT / "tests"
TOOLS = support.ROOT / "tools"
DIGESTS = {
    "92d0cce48232248d43c21d2a6f0042b4a35f3306b6f07a770b54adc890082c96",
    "c081dd376ba93a530dd044cffc81e70953e86d86f7d0796dc26bc1597302573d",
    "ee48a9c289450df1f6ff86ab26a96459867cd2876925f2f5a46b7f145640c2fe",
    "296c60515b57ea42d0a14467a462abfd0426ce8eacb341ea656f6cae4c09379c",
    "73060ad79f2c28d9235e910e8040ca93e7e6a611a3df4f0aa3d0cf3616b37ba5",
    "bbbf7a6412d6d3e8244ac1fda5e35a20037acee661288cb95b7b18cf469980aa",
    "dda18a0e21ae47c53b4309434cbc02ae8bf764fa83a6defbb719431242722aa7",
    "88045c652bed96f2ab5f11f72f57801a98832bf76379c2f5b8d26b519ba19a1e",
    "192a1cd9bb89b94a90083d4f115167e0cd5799b0f7a09dc1c975adab91f33513",
    "773d3399bf8835df44c2e3350f08b47bbc9f87ca07af3cd021aeea2c3d87df93",
    "ba01c45b9e6559cc161d40fba55dea333e1f47dec9deb643d52386dd4892bf97",
    "39db15dcd0925b902e74583720054685d69ef2f196053cb3986ebf8761812f38",
    "e4259c2df74185d27710ce973dec979e5a2a58266f3835788a6abf96d152ddf5",
    "3f17c8d3f0930b3ec1f18f73978163011cdb5343d50e79e2724ed60b73390f16",
    "6470c483f5dcb891a45aa57d806f99893adcbeb1bbd13676cc18f24cc8f369f2",
    "456cf73c569be56c85917812afdc16a1303b33f2dbf2d4f4c3c04e8029dccc3a",
    "0ab343088ebae2abe9ea8c6e2aa7fe87257df8ddba961ec578787e8dfb02396b",
    "8d3c6686ec306db55ac57683ca4c4b96b3650d8d63e95599f9d5d1a8d3f31956",
    "b229003f1ecb0c224a4278d996786da6734355f9a3cc20ce222e8383785b2a38",
    "b5cef039ed574d1d16090197a70f62727901a44df8cb18feda1039dc76d7e2c6",
    "460949757da002582f87a3ba514343408de6aa0bcdefce77ff19e5f4ffcf1782",
    "fbfc486980bc22fdd612e5e41bc5ca59064e55e703ea62b61208a6f284c6e004",
    "fbed70a828c22266870c9de028578234454b113b37a380464d8bc21eb2eb250b",
    "71c760cfb6b37aed7c36bf876780e5e55dcdb7b6f5d56e608c4ba833dc1df5e7",
    "277c4601458cd0e2dbc19b31f52c5143b29ff5cd4f900e6ecf5d68cebdf1ea11",
    "11faaada218efca6d82ec73ff825c1f9b84d438a524aba91646c1d999a647765",
    "8bf18252cb6dadd5f42fca108271e688696209cdb6fae22e32318b204e6eb37d",
    "788106ba719d9ce9378b96f7caef8420dce69ee0dabfd0b9a14e6630414675e0",
    "8b9c4b9a631f45eca6411cda6bff8ea681ee6c0668160de01ee3c64fd187096f",
    "9f5de4746866a7167d0fce7ca8e1dc8a41d360c433c083ed1b1d0988facf648a",
    "7e536390c68ecff1af63403bb425501a2e1b216ac56b295f558fe9cac0d2de56",
    "dc361a2c88179f6d427ec54b19c4ff328dffd027a8826fee149ad72f04afce06",
    "087926572a25ed84874039952c8d640f60ba09a69af619df138c123d995800bf",
    "36d191123f58c5e87d8fc83f2b9e925cd94efe4008e240e5684c3144bc7582e8",
    "6b963cc1c2d7d3a4efdc2aac4ae38a8ecbc4535ae84b6dc1440d4abadcd97956",
    "e642b12901a6ee51456f654c48cd0aa6e90afd64e035afbc97cfc542209c70f9",
    "011213183fbb358567c8e81d39a212a67149acf90a6a51429bbeb82359f6280e",
    "4d670d0cd402ffb6a8d4744e7c814b836d6c00e5d50f33cfc7b001d2e81b3162",
    "250f538541616fc974409233e52a7eb217aec8f2fcbb701bc6434d6bd8fcf3a2",
    "f1e05ba539763dcd75ec19c57ee545c988b173953749bfcb6f74f8dad44d953b",
    "bfc5a6b45b6a16128fbf94195a8b6895883b709e9ab0bf0bc5dc5a14fa18cf2f",
    "74e892c91130daa5e9c5ccdfa4555be059066ec373c5299559679abc05bbf304",
    "7a9d71d574b1ffa5c51e63457a21c7b843d4e161c80f1e855095fcf07ab15274",
    "1ab1514e03e3bf70a31295acf3a642a1425802243f487bb060b7ee5f8fe6d0b8",
    "f83e751ea54f8bea325d44cec8c156692775fa18f53270d5ef0a14e94c67a641",
    "cb302f70154b6e70e5db0b9fe72092b4fe4a92a47660c1ccf763305cb5260a37",
    "739a3c2271c0a23fd2d95b4bcfea74c696e22f6d5bc0a1569e138f239ac79bef",
    "5e689e2b01672bf33996e75d5e372ff60c536ce1599a1458e867cd8f4bef5160",
    "823412d1eacb67956220e532959f0104603057c88704863ca38e7cd188fda812",
    "03ff6f8d93ba6399cce302cf960fd73edc29116b08d37c511843576992feff60",
    "eda73a3961d53e41a1ac56a03698bee1204b589308d58966e2a8a07541001554",
    "c1cda26362828b69266512052b97cb3729e3b052e4ade47c0a1e3383defe73c7",
    "6d6e43fe2c4f8f8de710ba65af7a1b2f65bbc1030056c1215bcfb3186e6c33b0",
    "1a7b308d8df661bad4338cb6acfa57891ac9d97b434d315b993214248ca3ddb2",
    "75cf054234c387530f42ccd2a84a40a27ebddc54f61865780ba3a1c01284d4c8",
    "1f58b9145b24d108d7ac38887338b3ea3229833b9c1e418250343f907bfd1047",
    "3a9537f48f8ff1c0b0751e9b6cf9024ccbb669629db1ac0ea2c257b69f2f3777",
    "16fabadf61106ab9f27bb7cfa6a532f06b6223fc5fd66c4b9806b1987fed875d",
    "e69b7bb96b56c5a89a3b4d293a593537401c8fc6e59103fa61b67a686d1fafd2",
    "72c5ab8e6ccba577efada39ce121524b1bd5f319b97034dc2dad51b74ba89ee6",
    "295af2c55c713f23dc99ef57f9a4737d9c6e5439c051bbccc0c0b5f216cdf7e9",
    "364184b466b01b2e931930225fb356a48c19af6a697ecc009481d6ef63a9535a",
    "599dcccca11a5a4a16184c8d5387ff0adccf26770b17132325bf06e7818b99fa",
    "c3c0840988deb0007880b9aa1af5ffb5d5455043cce5f49caf2f964746fabc76",
    "5b928ebb97766164bb2065022fcc08d1143618aab7fc300e24d5313ca4d1dac2",
    "46116c66e1b8173864906f275ba50b9c85fe40e6243e6b08f03ccb263bc9f8ea",
    "ce78b0265a9776b69d52010d066cf67665ec55cb960005a0befa60b405de246a",
    "5ecd3684d51b7e52eeb601c9c0705621cafa992c824016f8be220a2f29351dd4",
    "3dff4c9c20193a08850ee75b4773798db23d043f117f81fec07b2ae1268fc04e",
    "7445e4464cd18769622404e398f5131ff7b4f9d72b0d50c5fb84388c769e2d33",
    "80c3c2beec3375907fb79b2bd446e8a504aea188fa039ce1927fff1ecfc0388b",
    "a8e0c577c76c6c75c6816e93e955d79e362c6fe4b6aa4d41ddd6966f14aa8aba",
    "da3c01050b1f352b33853bf17e408ba64e0b14423d4f7137a20906ed2e58e679",
    "0b46bb83c3e636a0323fd660aa64b5f1d392215b07bc3a06847996005e13b315",
    "227690d7c3030c812d93d4e09295831f6e820ab866e0d851852f1b5e4c50c5d2",
    "ba1c566a4bad288c22a0b7511458c92ca5822cd41632e51806e9ea75ed12d13d",
    "0cc51bbb0ff40eedc4ecb5c65c038f2b2d2212a340f0b0fe1a22c06ee721be9e",
    "8278f6cf68a5468aae960d9df07dca729f64b251387f8abe9ae8eaeb254f35dd",
}


def _files(folder):
    return [p for p in sorted(folder.rglob("*")) if p.is_file() and "__pycache__" not in p.parts
            and p.suffix != ".pyc"]


def _tokens(text):
    t = text.lower()
    return set(re.findall(r"[a-z0-9_]+", t)) | set(re.findall(r"[a-z0-9_\-]+", t))


class Imports(unittest.TestCase):

    def test_the_import_lines_name_the_standard_library_only(self):
        own_tests = {p.stem for p in TESTS.glob("*.py")}
        stdlib = set(sys.stdlib_module_names)
        checked = 0
        for p in _files(PACKAGE) + _files(TESTS) + _files(TOOLS):
            if p.suffix != ".py":
                continue
            tree = ast.parse(p.read_text(encoding="utf-8"), str(p))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    roots = [a.name.split(".")[0] for a in node.names]
                elif isinstance(node, ast.ImportFrom):
                    if node.level:
                        continue  # within the package
                    roots = [node.module.split(".")[0]]
                else:
                    continue
                for r in roots:
                    with self.subTest(file=p.name, module=r):
                        ok = r in stdlib or r == "holeform" or (TESTS in p.parents and r in own_tests)
                        self.assertTrue(ok, "%s imports %s" % (p.name, r))
                        checked += 1
        self.assertGreater(checked, 40)

    def test_the_package_itself_imports_nothing_but_itself_and_the_standard_library(self):
        for p in _files(PACKAGE):
            if p.suffix != ".py":
                continue
            tree = ast.parse(p.read_text(encoding="utf-8"), str(p))
            for node in ast.walk(tree):
                if isinstance(node, ast.Import):
                    for a in node.names:
                        self.assertIn(a.name.split(".")[0], sys.stdlib_module_names, p.name)
                elif isinstance(node, ast.ImportFrom) and not node.level:
                    self.assertIn(node.module.split(".")[0], sys.stdlib_module_names, p.name)

    def test_no_file_names_another_system_or_its_fields(self):
        self.assertEqual(78, len(DIGESTS))
        files = _files(PACKAGE) + _files(TESTS)
        self.assertGreater(len(files), 30)
        for p in files:
            with self.subTest(file=str(p.relative_to(support.ROOT))):
                found = sorted(t for t in _tokens(p.read_text(encoding="utf-8"))
                               if hashlib.sha256(t.encode("utf-8")).hexdigest() in DIGESTS)
                self.assertEqual([], found)

    def test_the_check_finds_a_planted_name(self):
        planted = "x = 1  # " + "".join(map(chr, (101, 114, 103, 111, 70, 111, 114, 103, 101)))
        found = [t for t in _tokens(planted) if hashlib.sha256(t.encode("utf-8")).hexdigest() in DIGESTS]
        self.assertEqual(1, len(found))
        planted = "".join(map(chr, (111, 98, 115, 101, 114, 118, 101, 95, 115, 101, 116, 115)))
        self.assertTrue(any(hashlib.sha256(t.encode("utf-8")).hexdigest() in DIGESTS for t in _tokens(planted)))


if __name__ == "__main__":
    unittest.main()
