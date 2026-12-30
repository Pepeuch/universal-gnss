set(filter_sources "src/rtcm_filter.c" "src/ug_rtcm_rules.cpp" "src/rtcm_profiles.c")
set(filter_dependencies esp_timer ug_rtcm)
idf_build_get_property(filter_profile UG_PROFILE)
if(NOT filter_profile STREQUAL "rover")
    list(APPEND filter_sources "src/ug_radio_rtcm_filter.cpp")
    list(APPEND filter_dependencies ug_gateway)
endif()
idf_component_register(
    SRCS ${filter_sources}
    INCLUDE_DIRS
        "include"
    REQUIRES ${filter_dependencies}
)

target_compile_features(${COMPONENT_LIB} PUBLIC cxx_std_17)
