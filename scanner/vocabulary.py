"""Bundle offline query aliases with a skill release."""
import json
from .common import ROOT, config


def build():
    vocab = {k:config(c) for k,c in {"education_stages":"stages","grades":"grades","resource_types":"resource_types",
                                      "education_systems":"education_systems"}.items()}
    vocab["subjects"] = {k:v["aliases"] for k,v in config("subjects").items()}
    vocab["topics"] = {k:v["aliases"] for k,v in config("topics").items()}
    vocab["topic_subjects"] = {k:v["subject"] for k,v in config("topics").items()}
    vocab["education_systems"] = {**vocab["education_systems"],"China":vocab["education_systems"]["China"]+["中国","中國"]}
    vocab["content_languages"] = {"zh":["中文资源","中文資源","Chinese-language"],
                                 "en":["英文资源","英文資源","English-language"]}
    return vocab


if __name__ == "__main__":
    target = ROOT/"skills"/"edu-radar"/"assets"/"vocabulary.json"
    target.write_text(json.dumps(build(),ensure_ascii=False,indent=2)+"\n",encoding="utf8")
