package com.lexiaudit.enterprise.dto;

import com.fasterxml.jackson.annotation.JsonProperty;

public class LegalReferenceDto {

    @JsonProperty("canonical_id")
    private String canonicalId;

    @JsonProperty("pillar")
    private String pillar;

    @JsonProperty("article_no")
    private Integer articleNo;

    @JsonProperty("law_name")
    private String lawName;

    @JsonProperty("title_fr")
    private String titleFr;

    @JsonProperty("text_fr")
    private String textFr;

    @JsonProperty("title_ar")
    private String titleAr;

    @JsonProperty("text_ar")
    private String textAr;

    @JsonProperty("similarity_score")
    private Double similarityScore;

    public LegalReferenceDto() {}

    public String getCanonicalId() { return canonicalId; }
    public void setCanonicalId(String canonicalId) { this.canonicalId = canonicalId; }

    public String getPillar() { return pillar; }
    public void setPillar(String pillar) { this.pillar = pillar; }

    public Integer getArticleNo() { return articleNo; }
    public void setArticleNo(Integer articleNo) { this.articleNo = articleNo; }

    public String getLawName() { return lawName; }
    public void setLawName(String lawName) { this.lawName = lawName; }

    public String getTitleFr() { return titleFr; }
    public void setTitleFr(String titleFr) { this.titleFr = titleFr; }

    public String getTextFr() { return textFr; }
    public void setTextFr(String textFr) { this.textFr = textFr; }

    public String getTitleAr() { return titleAr; }
    public void setTitleAr(String titleAr) { this.titleAr = titleAr; }

    public String getTextAr() { return textAr; }
    public void setTextAr(String textAr) { this.textAr = textAr; }

    public Double getSimilarityScore() { return similarityScore; }
    public void setSimilarityScore(Double similarityScore) { this.similarityScore = similarityScore; }
}
