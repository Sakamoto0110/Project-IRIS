// Headless Pixie SDK check. The probe reads the actual GLB delivered to the game.
#include <pixie/runtime/ModelInstance3D.hpp>
#include <nlohmann/json.hpp>
#ifdef IRIS_LOCOMOTION
#include "IrisLocomotion.hpp"
#include <fstream>
#endif

#include <algorithm>
#include <cmath>
#include <filesystem>
#include <iostream>
#include <memory>
#include <stdexcept>
#include <string>
#include <string_view>
#include <vector>

namespace {
using Json = nlohmann::json;
using Index = std::size_t;
using Instance = pixie::ModelInstance3D;

void Check(bool condition, const std::string& message) {
    if (!condition) throw std::runtime_error(message);
}

struct Part {
    Index node, primitive;
    std::vector<pxVec3f> rest;
};

std::vector<Part> Inspect(Instance& instance, Json& result, bool gameplay, bool textured) {
    const auto& asset = instance.Asset();
    result["skins"] = asset.skins.size();
    result["meshes"] = asset.meshes.size();
    result["clips"] = asset.clips.size();
    result["materials"] = asset.materials.size();
    result["textures"] = asset.textures.size();
    result["decodedImages"] = Json::array();
    for (const auto& image : asset.images) {
        Check(image.width > 0 && image.height > 0 &&
              image.pixels.size() == Index(image.width) * image.height * 4, "Invalid decoded RGBA image");
        result["decodedImages"].push_back({{"width", image.width}, {"height", image.height}});
    }
    Check(asset.skins.size() == 1, "Expected one character skin");
    const auto& skin = asset.skins.front();
    result["joints"] = skin.joints.size();
    Check(skin.joints.size() == skin.inverseBind.size(), "Incomplete bind matrices");
    Check(skin.joints.size() == (gameplay ? 64u : 62u), "Unexpected joint count for selected Iris profile");
    for (const auto* name : {"head", "hand.L", "hand.R", "neck", "chest", "eye.L", "eye.R"}) {
        if (!gameplay && std::string_view(name).starts_with("eye.")) continue;
        const auto id = instance.FindNode(name);
        Check(id && std::ranges::find(skin.joints, *id) != skin.joints.end(), std::string("Missing joint ") + name);
    }
    Index weights = 0, mapped = 0, vertices = 0;
    std::vector<Part> parts;
    for (Index n = 0; n < asset.nodes.size(); ++n) {
        const auto& node = asset.nodes[n];
        if (!node.mesh) continue;
        Check(node.skin.has_value(), "Expected a skinned character mesh");
        weights += node.weights.size();
        const auto& mesh = asset.meshes.at(*node.mesh);
        for (Index p = 0; p < mesh.size(); ++p) {
            const auto& src = mesh[p];
            const auto& material = asset.materials.at(src.material);
            if (material.baseColor) {
                const auto& texture = asset.textures.at(*material.baseColor);
                Check(texture.image < asset.images.size(), "Missing base color image");
                ++mapped;
            }
            pixie::Mesh3D rest;
            instance.Deform(n, p, rest);
            Check(!rest.vertices.empty() && rest.vertices.size() == src.influences.size(), "Missing skinned vertices");
            Part part{n, p, {}};
            for (const auto& v : rest.vertices) part.rest.push_back(v.position);
            vertices += part.rest.size();
            parts.push_back(std::move(part));
        }
    }
    result["morphWeights"] = weights;
    result["vertices"] = vertices;
    result["primitives"] = parts.size();
    result["baseColorPrimitives"] = mapped;
    Check(!textured || mapped > 0, "Expected a decoded base color map on a skinned primitive");
    Check(weights == 21, "Expected 21 Iris morph weights");
    return parts;
}

// Validate finite output rather than triangle area. Closing a lid deliberately
// collapses some triangles in a posed mesh.
float Displacement(const Instance& actor, const std::vector<Part>& parts) {
    float maximum = 0;
    pixie::Mesh3D posed;
    for (const auto& part : parts) {
        actor.Deform(part.node, part.primitive, posed);
        Check(posed.vertices.size() == part.rest.size(), "Vertex count changed with the pose");
        for (Index i = 0; i < posed.vertices.size(); ++i) {
            const auto& v = posed.vertices[i];
            const auto distance = glm::distance(v.position, part.rest[i]);
            const auto length = glm::dot(v.normal, v.normal);
            if (!std::isfinite(distance) || !std::isfinite(length) || length <= 0 ||
                !std::isfinite(v.uv.x) || !std::isfinite(v.uv.y)) {
                throw std::runtime_error("Invalid vertex on " + actor.Asset().nodes[part.node].name);
            }
            maximum = std::max(maximum, distance);
        }
    }
    return maximum;
}

void Sample(Instance& actor, const std::vector<Part>& parts, bool gameplay, Json& result) {
    const auto& asset = actor.Asset();
    if (gameplay) {
        for (const auto* name : {"Idle", "Walk", "Run", "WalkBack", "StrafeLeft", "StrafeRight",
                                 "RunBack", "RunStrafeLeft", "RunStrafeRight", "Wave", "SitIdle", "SitDown", "StandUp",
                                 "TurnLeft20", "TurnLeft45", "TurnLeft90", "TurnLeft180",
                                 "TurnRight20", "TurnRight45", "TurnRight90", "TurnRight180"}) {
            Check(actor.FindClip(name).has_value(), std::string("Missing gameplay clip ") + name);
        }
    }
    Check(!asset.clips.empty(), "No playable clips");
    result["samplesPerClip"] = 5;
    result["playback"] = Json::array();
    float peak = 0;
    for (Index i = 0; i < asset.clips.size(); ++i) {
        const auto& clip = asset.clips[i];
        Check(clip.duration > 0 && actor.Play(i, false), "Cannot play " + clip.name);
        float movement = 0;
        for (const double t : {0., .25, .5, .75, 1.}) {
            Check(actor.Seek(clip.duration * t), "Cannot seek " + clip.name);
            movement = std::max(movement, Displacement(actor, parts));
        }
        peak = std::max(peak, movement);
        result["playback"].push_back({{"clip", clip.name}, {"durationSeconds", clip.duration},
                                      {"maxOffsetFromRestMeters", movement}});
    }
    Check(peak > 1e-4f, "No visible skin deformation across samples");
    actor.Stop();
    for (Index n = 0; n < asset.nodes.size(); ++n) {
        const auto& names = asset.nodes[n].targetNames;
        const auto blink = std::ranges::find(names, "Blink.L");
        if (blink == names.end()) continue;
        const auto index = static_cast<Index>(blink - names.begin());
        Check(actor.SetExpression(n, index, 1.f), "Blink.L override failed");
        actor.Advance(0);
        const auto delta = Displacement(actor, parts);
        Check(delta > 1e-5f, "Blink.L did not deform the mesh");
        result["blinkOffsetMeters"] = delta;
        Check(actor.SetExpression(n, index, std::nullopt), "Blink.L release failed");
        actor.Advance(0);
        Check(Displacement(actor, parts) < 1e-5f, "Releasing blink did not restore rest pose");
        return;
    }
    throw std::runtime_error("Missing Blink.L morph target");
}
} // namespace

int wmain(int argc, wchar_t** argv) {
    Json result{{"ok", false}, {"sdkId", PIXIE_SDK_ID}, {"sdkBuildId", PIXIE_SDK_BUILD_ID},
                {"sdkProfile", PIXIE_SDK_PROFILE_NAME}, {"configuration", PIXIE_SDK_CONFIGURATION},
                {"scope", "Native import, texture decoding, CPU animation, morphs and skinning"}};
    try {
        Check(argc >= 2, "Usage: IrisPixieProbe <actor.glb> [--gameplay] [--require-texture]");
        bool gameplay = false, texture = false;
        for (int i = 2; i < argc; ++i) {
            const std::wstring_view option(argv[i]);
            if (option == L"--gameplay") gameplay = true;
            else if (option == L"--require-texture") texture = true;
            else throw std::runtime_error("Unknown option");
        }
        result["gameplay"] = gameplay;
        result["requireTexture"] = texture;
        std::string error;
        auto imported = pixie::LoadModelGlb(std::filesystem::path(argv[1]), error);
        Check(imported.has_value(), "LoadModelGlb: " + error);
        Instance actor(std::make_shared<const pixie::ModelAsset3D>(std::move(*imported)));
        const auto parts = Inspect(actor, result, gameplay, texture);
        Sample(actor, parts, gameplay, result);
#ifdef IRIS_LOCOMOTION
        if (gameplay) {
            const auto mapping = std::filesystem::path(argv[1]).replace_extension(L".json");
            const auto config = Json::parse(std::ifstream(mapping));
            titan::IrisLocomotion controller;
            Check(controller.Bind(actor, config) && controller.Enabled(), "Lumen locomotion mapping rejected");
            result["lumenLocomotionBound"] = true;
        }
#endif
        result["ok"] = true;
    } catch (const std::exception& e) {
        result["error"] = e.what();
    }
    std::cout << result.dump(-1, ' ', true) << '\n';
    return result["ok"].get<bool>() ? 0 : 1;
}
