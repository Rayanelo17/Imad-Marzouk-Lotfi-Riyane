package com.lexiaudit.enterprise.dto;

import com.fasterxml.jackson.annotation.JsonProperty;
import jakarta.validation.constraints.NotBlank;

public class ClauseDto {

    @JsonProperty("id")
    private String id;

    @NotBlank(message = "Le texte de la clause ne peut pas être vide")
    @JsonProperty("text")
    private String text;

    public ClauseDto() {}

    public ClauseDto(String id, String text) {
        this.id = id;
        this.text = text;
    }

    public String getId() { return id; }
    public void setId(String id) { this.id = id; }

    public String getText() { return text; }
    public void setText(String text) { this.text = text; }
}
